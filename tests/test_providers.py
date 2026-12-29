import json
from pathlib import Path
import threading
import time
import unittest
from unittest.mock import patch
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from http.server import ThreadingHTTPServer
from server import Room,make_handler
from provider_team import ProviderTeam,ProviderError

SETTINGS=dict(mode='api',confirm_api=True,goal='Draft a note',draft='openai',review='gemini',
              openai_model='gpt-4.1-mini',gemini_model='gemini-3.8-flash',
              openai_key='fixture-openai-12345',gemini_key='fixture-gemini-12345')


class DesktopTests(unittest.TestCase):
    def setUp(self):
        self.room=Room(':memory:')
        self.http=ThreadingHTTPServer(('127.0.0.1',0),make_handler(self.room,'test',0))
        self.http.RequestHandlerClass=make_handler(self.room,'test',self.http.server_port,desktop_dir=Path('.'))
        threading.Thread(target=self.http.serve_forever,daemon=True).start()

    def tearDown(self):
        self.http.shutdown()
        self.http.server_close()
        self.room.db.close()

    def api(self,path,body=None,token='test'):
        req=Request('http://127.0.0.1:'+str(self.http.server_port)+path,
                    None if body is None else json.dumps(body).encode(),
                    {'Authorization':'Bearer '+token,'Content-Type':'application/json'})
        with urlopen(req) as r:
            return r.read() if body is None else json.load(r)

    def wait(self):
        for _ in range(300):
            state=self.room.state()
            if state['run']['status']!='running':
                return state
            time.sleep(.01)
        self.fail('Timed out')

    def test_mixed_team_and_private_pair(self):
        calls=[]
        def fake(host,path,headers,data):
            calls.append((host,path,headers,data))
            if host=='api.openai.com':
                return dict(status='completed',output=[dict(type='message',content=[dict(type='output_text',text='draft text')])])
            return dict(candidates=[dict(finishReason='STOP',content=dict(parts=[dict(thought=True,text='hidden'),dict(text='review text')]))])
        with patch('provider_team.post',fake):
            self.api('/api/team-start',SETTINGS)
            state=self.wait()
        self.assertEqual(state['run']['status'],'complete')
        self.assertEqual(len(calls),2)
        self.assertEqual(calls[0][2],{'Authorization':'Bearer '+SETTINGS['openai_key']})
        self.assertFalse(calls[0][3]['store'])
        self.assertEqual(calls[1][0],'generativelanguage.googleapis.com')
        self.assertEqual(calls[1][2],{'x-goog-api-key':SETTINGS['gemini_key']})
        self.assertIn('draft text',str(calls[1][3]))
        self.room.apply('artifact',{'title':'Other','body':'other text'},'You')
        pair=self.api('/api/review-pair',{'task':state['run']['task_id']})
        self.assertEqual([a['body'] for a in pair['artifacts']],['draft text','review text'])
        self.assertNotIn('fixture-',json.dumps(self.api('/api/export',{})))
        self.assertIn(b'nonce=',self.api('/review.html'))

    def test_no_external_calls_without_consent_or_from_manager(self):
        manager=self.room.apply('agent',dict(name='manager',manager=True),'You',True)
        with patch('provider_team.post') as send:
            for changes in [dict(confirm_api=False),dict(openai_model='gpt-../invalid'),dict(gemini_key='')]:
                with self.assertRaises(HTTPError):
                    self.api('/api/team-start',{**SETTINGS,**changes})
            for route,data in [('/api/team-start',SETTINGS),('/api/review-pair',{'task':1}),('/review.html',None)]:
                with self.assertRaises(HTTPError):
                    self.api(route,data,manager['token'])
            send.assert_not_called()

    def test_review_case_routes(self):
        for case in ('build-events','ci-runs'):
            path='/review.html?case='+case
            self.assertIn(b'id="runs"',self.api(path))
            with self.assertRaises(HTTPError) as error:
                self.api(path,token='invalid')
            self.assertEqual(error.exception.code,403)
        with self.assertRaises(HTTPError) as error:
            self.api('/review.html?case=unknown')
        self.assertEqual(error.exception.code,404)

    def test_eight_agents_and_confirmation(self):
        rows=[dict(role='Critic',slot='review') for _ in range(6)]
        settings=dict(SETTINGS,specialists=rows)
        def fake(host,path,headers,payload):
            if host=='api.openai.com':
                return dict(status='completed',output=[dict(type='message',content=[dict(type='output_text',text='draft')])])
            return dict(candidates=[dict(finishReason='STOP',content=dict(parts=[dict(text='specialist note')]))])
        with patch('provider_team.post',side_effect=fake) as send:
            for bad in [settings,dict(settings,confirmed_calls=7),dict(settings,specialists=rows*2,confirmed_calls=14)]:
                with self.assertRaises(HTTPError):
                    self.api('/api/team-start',bad)
            send.assert_not_called()
            self.api('/api/team-start',dict(settings,confirmed_calls=8))
            state=self.wait()
            self.assertEqual(state['run']['status'],'complete')
            self.assertEqual(send.call_count,8)
            self.assertIn('specialist note',str(send.call_args.args[-1]))
            self.assertEqual(len(state['artifacts']),8)
            self.assertEqual(len(self.api('/api/review-pair',{'task':1})['artifacts']),2)

    def test_one_key_and_no_retry_or_key_in_errors(self):
        data={**SETTINGS,'review':'openai'}
        del data['gemini_key']
        with patch('provider_team.post',side_effect=ProviderError(SETTINGS['openai_key'])) as post:
            self.api('/api/team-start',data)
            state=self.wait()
            post.assert_called_once()
        self.assertEqual(state['run']['status'],'failed')
        self.assertNotIn(SETTINGS['openai_key'],json.dumps(state))
        self.assertFalse(state['artifacts'])

    def test_mixed_team_routes_and_key_isolation(self):
        members=[
            dict(provider='openai',model='gpt-4.1-mini',key='test-openai-first'),
            dict(provider='claude',model='claude-sonnet-4-6',key='test-claude-second'),
            dict(provider='ollama',model='example:8b'),
            dict(provider='gemini',model='gemini-2.5-flash',key='test-gemini-third'),
            dict(provider='openai',model='gpt-4.1-mini',key='test-openai-last')]
        data=dict(mode='api',members=members,goal='test',confirm_api=True,confirmed_calls=4,
                  specialists=[dict(role=r,slot='review') for r in ('Critic','Editor','Analyst')])
        def fake(host,path,headers,payload):
            if host=='api.anthropic.com':
                self.assertEqual(path,'/v1/messages')
                return dict(stop_reason='end_turn',content=[dict(type='text',text='critique')])
            if host=='api.openai.com':
                return dict(status='completed',output=[dict(type='message',content=[dict(type='output_text',text='ok')])])
            return dict(candidates=[dict(finishReason='STOP',content=dict(parts=[dict(text='notes')]))])
        def local(path,payload=None):
            if path=='tags':
                return dict(models=[dict(name='example:8b',size=100),dict(name='remote',size=10,remote_host='cloud')])
            self.assertIn('critique',payload['messages'][0]['content'])
            return dict(done=True,message=dict(content='edited'))
        with patch('provider_team.ollama',side_effect=local),patch('provider_team.post',side_effect=fake) as send:
            self.assertEqual(self.api('/api/local-models',{})['models'],['example:8b'])
            for bad in [dict(data,confirmed_calls=3),dict(data,goal=members[1]['key']),
                        dict(data,members=members[:-1]),dict(data,members=members[:2]+[dict(provider='ollama',model='remote')]+members[3:])]:
                with self.assertRaises(HTTPError):
                    self.api('/api/team-start',bad)
            send.assert_not_called()
            self.api('/api/team-start',data)
            state=self.wait()
            self.assertEqual(state['run']['status'],'complete')
            self.assertEqual(len(state['artifacts']),5)
            self.assertEqual(send.call_count,4)
            for call,member in zip(send.call_args_list,[m for m in members if 'key' in m]):
                self.assertIn(member['key'],str(call.args[2]))
                self.assertNotIn(member['key'],json.dumps(state))
                self.assertNotIn(member['key'],str(send.call_args_list[0].args[3]))
                for other in members:
                    if other is not member and 'key' in other:
                        self.assertNotIn(other['key'],str(call))
            self.assertIn('edited',str(send.call_args_list[2].args[3]))

    def test_claude_rejects_partial_or_secret_output(self):
        member=dict(provider='claude',model='claude-sonnet-4-6',key='test-claude-secret')
        engine=ProviderTeam(dict(members=[member,member],confirm_api=True,confirmed_calls=2))
        for stop,body in [('max_tokens','partial'),('end_turn',member['key'])]:
            with patch('provider_team.post',return_value=dict(stop_reason=stop,content=[dict(type='text',text=body)])):
                with self.assertRaises(ProviderError):
                    engine.generate(engine.models[0],'test')
