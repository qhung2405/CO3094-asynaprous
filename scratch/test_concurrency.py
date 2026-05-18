import threading
import urllib.request
import time

def send_request(id):
    print(f"Thread {id}: Sending request...")
    try:
        # Use a path that exists in the sample app
        url = "http://127.0.0.1:8080/login"
        # The sample app's /login expects POST
        req = urllib.request.Request(url, method="POST", data=b'{"test": "data"}')
        req.add_header("Host", "127.0.0.1:8080")
        with urllib.request.urlopen(req) as response:
            data = response.read()
            print(f"Thread {id}: Received response: {data.decode()}")
    except Exception as e:
        print(f"Thread {id}: Error: {e}")

threads = []
for i in range(5):
    t = threading.Thread(target=send_request, args=(i,))
    threads.append(t)
    t.start()

for t in threads:
    t.join()
