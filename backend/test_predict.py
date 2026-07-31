import json
import urllib.request

with open(r"..\sample_request.json", "rb") as f:
    data = f.read()
req = urllib.request.Request('http://127.0.0.1:5000/predict', data=data, headers={'Content-Type': 'application/json'})
print(urllib.request.urlopen(req).read().decode())
