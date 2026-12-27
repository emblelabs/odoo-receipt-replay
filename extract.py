"""Collect the four distinct counts once in an unused file."""
import argparse
from contextlib import closing
import csv
from hashlib import sha256
from http.client import HTTPConnection, HTTPException
import json
from pathlib import Path
import socket
import subprocess
import time

SOURCE = Path(__file__).parent
MODEL_SHA = '9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031'
HOST = '127.0.0.1'
SCHEMA = {'type':'object', 'properties':{'choice':{'type':'string','enum':['10','2','unknown']}},
          'required':['choice'], 'additionalProperties':False}


def prompt(message):
    return ('Read one warehouse note. What is the count reported for this receipt? '
            'Return the quantity in this delivery or correction, excluding anything still due. '
            'Return only a JSON object with choice equal to "10", "2", or "unknown". '
            'Use "unknown" if the note does not specify one count. Note: ' + message)


def messages():
    with (SOURCE/'events.csv').open(encoding='utf8', newline='') as f:
        return list(csv.DictReader(f))


def ask(port, message):
    body = dict(model='cartons', temperature=0, seed=42, max_tokens=40, json_schema=SCHEMA,
                messages=[dict(role='user',content=prompt(message))],cache_prompt=False)
    with closing(HTTPConnection(HOST,port,timeout=30)) as c:
        c.request('POST','/v1/chat/completions',json.dumps(body),{'Content-Type':'application/json'})
        response = c.getresponse()
        if response.status != 200:
            return {'status':'http_error'}
        choice = json.load(response)['choices'][0]
        return dict(status=choice['finish_reason'],output=choice['message']['content'])


def generate(model, dest):
    rows = messages()
    if sha256(model.read_bytes()).hexdigest()!=MODEL_SHA:
        raise ValueError('Wrong model')
    with socket.socket() as s:
        s.bind((HOST,0))
        port = s.getsockname()[1]
    args = ['llama-server','-m',str(model),'--host',HOST,'--port',str(port),'--alias','cartons',
            '-c','2048','-np','1','--reasoning','off','--no-cache-prompt','--no-webui']
    proc = subprocess.Popen(args,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for _ in range(90):
            if proc.poll() is not None:
                raise RuntimeError('Local server stopped')
            try:
                with closing(HTTPConnection(HOST,port,timeout=2)) as c:
                    c.request('GET','/health')
                    if c.getresponse().status==200:
                        break
            except (OSError,HTTPException):
                pass
            time.sleep(0.5)
        else:
            raise RuntimeError('Local server unavailable')
        with dest.open('x',encoding='utf8') as f:
            for note in dict.fromkeys(row['message'] for row in rows):
                try:
                    result = ask(port,note) if proc.poll() is None else {'status':'unavailable'}
                except (OSError,HTTPException,KeyError,TypeError,IndexError,ValueError):
                    result = {'status':'request_error'}
                f.write(json.dumps(dict(note=note,**result))+'\n')
                f.flush()
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
            proc.wait()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model',type=Path)
    parser.add_argument('dest',type=Path)
    opts=parser.parse_args()
    generate(opts.model,opts.dest)
