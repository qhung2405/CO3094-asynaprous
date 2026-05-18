import os
import json
import urllib.request
from daemon import AsynapRous

app = AsynapRous()

# Global state
MESSAGES = [] 
PEERS = []
USERS_DB = {"admin": "password123", "user1": "pass1", "user2": "pass2", "student": "mmt2026"}

CORS_HEADERS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "POST, GET, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type, Authorization"
}

@app.route('/login', methods=['POST', 'GET'])
def login(headers="guest", body="anonymous", auth=None, cookies=None):
    if auth:
        username, password = auth
        if username in USERS_DB and USERS_DB[username] == password:
            return {
                "status_code": 200,
                "body": json.dumps({"message": "Welcome"}),
                "cookies": {"sessionid": "session-{}".format(username), "user": username}
            }
    return {
        "status_code": 401,
        "headers": {"WWW-Authenticate": 'Basic realm="Chat"'},
        "body": json.dumps({"message": "Unauthorized"})
    }

@app.route('/', methods=['GET'])
def index(headers, body, auth=None, cookies=None):
    if not auth or auth[0] not in USERS_DB or USERS_DB[auth[0]] != auth[1]:
        return login(headers, body, auth, cookies)
    try:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        chat_path = os.path.join(base_dir, "www", "chat.html")
        with open(chat_path, "r", encoding="utf-8") as f:
            content = f.read().replace("{{username}}", auth[0])
        return {"status_code": 200, "headers": {"Content-Type": "text/html"}, "body": content}
    except Exception as e:
        return "Error loading chat interface: {}".format(e)

@app.route('/register', methods=['POST', 'OPTIONS'])
def register(headers, body, auth=None, cookies=None):
    global PEERS
    method = headers.get('method') or headers.get('Method')
    if method == 'OPTIONS' or not body or body == "anonymous":
        return {"status_code": 200, "headers": CORS_HEADERS, "body": ""}
    try:
        data = json.loads(body)
        peer = {"username": data.get('username'), "ip": data['ip'], "port": data['port']}
        PEERS = [p for p in PEERS if p['username'] != peer['username']]
        PEERS.append(peer)
        return {"status_code": 200, "headers": CORS_HEADERS, "body": json.dumps({"status": "success", "peer_count": len(PEERS)})}
    except:
        return {"status_code": 400, "headers": CORS_HEADERS, "body": "Error"}

@app.route('/get-list', methods=['GET', 'OPTIONS'])
def get_list(headers, body, auth=None, cookies=None):
    method = headers.get('method') or headers.get('Method')
    if method == 'OPTIONS':
        return {"status_code": 200, "headers": CORS_HEADERS, "body": ""}
    return {"status_code": 200, "headers": CORS_HEADERS, "body": json.dumps(PEERS)}

@app.route('/send-msg', methods=['POST'])
def send_msg(headers, body, auth=None, cookies=None):
    global PEERS
    try:
        data = json.loads(body)
        MESSAGES.append(data) # Local save
        recipient = data.get('recipient', 'all')
        
        # Discovery update
        target_peers = PEERS
        try:
            with urllib.request.urlopen("http://192.168.2.90:5000/get-list", timeout=1) as r:
                target_peers = json.loads(r.read().decode('utf-8'))
                PEERS = target_peers
        except: pass

        msg_data = json.dumps(data).encode('utf-8')
        send_list = target_peers if recipient == 'all' else [p for p in target_peers if p['username'] == recipient]
        
        for p in send_list:
            if str(p['port']) == str(app.port): continue
            try:
                req = urllib.request.Request("http://{}:{}/receive-msg".format(p['ip'], p['port']), data=msg_data, method='POST')
                req.add_header('Content-Type', 'application/json')
                urllib.request.urlopen(req, timeout=1)
            except: pass
        return json.dumps({"status": "sent"})
    except: return "Error"

@app.route('/receive-msg', methods=['POST', 'OPTIONS'])
def receive_msg(headers, body, auth=None, cookies=None):
    method = headers.get('method') or headers.get('Method')
    if method == 'OPTIONS' or not body or body == "anonymous":
        return {"status_code": 200, "headers": CORS_HEADERS, "body": ""}
    try:
        MESSAGES.append(json.loads(body))
        return {"status_code": 200, "headers": CORS_HEADERS, "body": "ok"}
    except: return "Error"

@app.route('/history', methods=['GET'])
def history(headers, body, auth=None, cookies=None):
    return json.dumps(MESSAGES)

def create_sampleapp(ip, port):
    app.prepare_address(ip, port)
    app.run()
