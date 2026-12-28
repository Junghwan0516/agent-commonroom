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


class ProviderTeam:
    def __init__(self, data):
        if data.get('confirm_api') is not True:
            raise ValueError('Confirm provider usage first')
        self.routes = {}
        names = []
        for role in ('draft','review'):
            provider = data.get(role)
            if provider not in ('openai','gemini'):
                raise ValueError('Select a provider')
            model = data.get(provider+'_model')
            key = data.get(provider+'_key')
            prefix = 'gpt-' if provider == 'openai' else 'gemini-'
            if not isinstance(model,str) or not re.fullmatch(prefix+r'[A-Za-z0-9._-]{1,40}', model):
                raise ValueError('Check the model ID')
            if not isinstance(key,str) or not re.fullmatch(r'[A-Za-z0-9_.-]{12,512}',key):
                raise ValueError('Check the selected API key')
            if key in model or key in str(data.get('goal','')):
                raise ValueError('Keep credentials out of shared text')
            label = model+' ('+role+')'
            names.append(label)
            self.routes[label]=(provider,model,key)
        if any(k in name for _,_,k in self.routes.values() for name in names):
            raise ValueError('Keep credentials out of shared text')
        self.models=tuple(names)

    def prepare(self, progress):
        progress('prepare')

    def generate(self, label, prompt):
        provider,model,key=self.routes[label]
        if provider=='openai':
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
        if not body or len(body)>16000 or any(k in body for _,_,k in self.routes.values()):
            raise ProviderError('invalid output')
        return dict(done=True,message=dict(content=body))
