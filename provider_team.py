"""Explicit, one-run desktop credentials. Never follow redirects or retry."""
import http.client
import json
import re
import ssl


class ProviderError(Exception):
    pass


def post(host, path, headers, payload):
    import certifi
    connection = http.client.HTTPSConnection(host, timeout=120,
        context=ssl.create_default_context(cafile=certifi.where()))
    try:
        connection.request('POST', path, json.dumps(payload).encode(),
                           {'Content-Type': 'application/json', **headers})
        response = connection.getresponse()
        if response.status != 200:
            raise ProviderError(str(response.status))
        return json.loads(response.read(2_000_000))
    finally:
        connection.close()


def ollama(path, payload=None):
    from urllib.request import Request, build_opener, ProxyHandler
    from local_team import LocalOnly, OLLAMA
    request = Request(OLLAMA+path, None if payload is None else json.dumps(payload).encode(),
                      {'Content-Type':'application/json'})
    with build_opener(ProxyHandler({}), LocalOnly()).open(request, timeout=180 if payload else 3) as response:
        return json.loads(response.read(2_000_000))


def installed():
    try:
        return sorted({m['name'] for m in ollama('tags')['models']
                       if m.get('size',0)>0 and not m.get('remote_host') and not m.get('remote_model')
                       and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}',m['name'])
                       and not m['name'].lower().endswith(('-cloud',':cloud'))})
    except (OSError, ValueError, KeyError, TypeError, AttributeError, http.client.HTTPException):
        return []


class ProviderTeam:
    def __init__(self, data):
        if data.get('confirm_api') is not True:
            raise ValueError('Confirm provider usage first')
        self.routes = {}
        self.per_role = 'members' in data
        rows = data.get('members')
        if not self.per_role:
            rows = []
            for role in ('draft','review'):
                provider = data.get(role)
                if provider not in ('openai','gemini'):
                    raise ValueError('Select a provider')
                rows.append(dict(provider=provider,model=data.get(provider+'_model'),key=data.get(provider+'_key')))
        if not isinstance(rows,list) or (self.per_role and len(rows)!=len(data.get('specialists',[]))+2):
            raise ValueError('Check team size')
        if not 2 <= len(rows) <= 8:
            raise ValueError('Check team size')
        local = None
        for i,row in enumerate(rows):
            if not isinstance(row,dict):
                raise ValueError('Check team member')
            provider,model,key = row.get('provider'),row.get('model'),row.get('key','')
            if not isinstance(model,str):
                raise ValueError('Check the model ID')
            if provider=='ollama':
                if local is None:
                    local = installed()
                if key != '' or model not in local:
                    raise ValueError('Choose an installed local Ollama model')
            else:
                prefixes={'openai':r'(?:gpt-|o[1-9])','gemini':'gemini-','claude':'claude-'}
                if provider not in ('openai','gemini','claude') or not re.fullmatch(prefixes[provider]+r'[A-Za-z0-9._-]{0,96}',model):
                    raise ValueError('Check the model ID')
                if not isinstance(key,str) or not re.fullmatch(r'[A-Za-z0-9_.-]{12,512}',key):
                    raise ValueError('Check the selected API key')
            label = f'{i+1}. {model}'[:60] if self.per_role else model[:50]+(' (draft)' if not i else ' (review)')
            self.routes[label]=(provider,model,key)
        if self.per_role and (type(data.get('confirmed_calls')) is not int or
                data['confirmed_calls']!=sum(p!='ollama' for p,_,_ in self.routes.values())):
            raise ValueError('Confirm the number of external calls')
        for _,_,key in self.routes.values():
            if key and (key in str(data.get('goal','')) or any(key in m for _,m,_ in self.routes.values())):
                raise ValueError('Keep credentials out of shared text')
        self.models=tuple(self.routes)

    def prepare(self, progress):
        progress('prepare')

    def generate(self, label, prompt):
        provider,model,key=self.routes[label]
        if provider=='ollama':
            if model not in installed():
                raise ProviderError('local model unavailable')
            payload=dict(model=model,stream=False,messages=[dict(role='user',content=prompt)],
                         options=dict(num_predict=2048,temperature=0))
            if model.startswith('qwen3:'):
                payload['think']=False
            result=ollama('chat',payload)
            if not result.get('done') or result.get('done_reason')=='length':
                raise ProviderError('incomplete')
            parts=[dict(text=result['message']['content'])]
        elif provider=='claude':
            result=post('api.anthropic.com','/v1/messages',
                        {'x-api-key':key,'anthropic-version':'2023-06-01'},
                        dict(model=model,max_tokens=2048,messages=[dict(role='user',content=prompt)]))
            if result.get('stop_reason') not in ('end_turn','stop_sequence'):
                raise ProviderError('incomplete')
            parts=[block for block in result['content'] if block.get('type')=='text']
        elif provider=='openai':
            result=post('api.openai.com','/v1/responses',{'Authorization':'Bearer '+key},
                        dict(model=model,input=prompt,store=False,max_output_tokens=2048))
            if result.get('status')!='completed':
                raise ProviderError('incomplete')
            parts=[p for item in result['output'] if item.get('type')=='message'
                   for p in item['content'] if p.get('type')=='output_text']
        else:
            result=post('generativelanguage.googleapis.com','/v1beta/models/'+model+':generateContent',
                        {'x-goog-api-key':key},dict(contents=[dict(role='user',parts=[dict(text=prompt)])],
                        generationConfig=dict(maxOutputTokens=2048)))
            candidate=result['candidates'][0]
            if candidate.get('finishReason')!='STOP':
                raise ProviderError('incomplete')
            parts=[p for p in candidate['content']['parts'] if not p.get('thought')]
        body='\n'.join(p.get('text','') for p in parts).strip()
        if not body or len(body)>16000 or any(k and k in body for _,_,k in self.routes.values()):
            raise ProviderError('invalid output')
        return dict(done=True,message=dict(content=body))
