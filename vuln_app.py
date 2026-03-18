"""
vulnerable_app.py
-----------------
Aplicação Flask INTENCIONALMENTE VULNERÁVEL para fins didáticos.

OBJECTIVO DO ATACANTE:
  - Aceder ao painel /ui/admin sem conhecer a password do admin.

NÃO USAR EM PRODUÇÃO.
"""

import hmac
import hashlib
import base64
import json
import time
import struct

from flask import Flask, request, jsonify, render_template, redirect, url_for, make_response

app = Flask(__name__)


_KEY_B64   = "czNjcjN0"                    # base64.b64encode(b"s3cr3t")
_KEY_BASE  = base64.b64decode(_KEY_B64)

_startup   = time.localtime()
_minutes   = _startup.tm_hour * 60 + _startup.tm_min
_xor_pad   = (struct.pack("<H", _minutes) * (len(_KEY_BASE) // 2 + 1))[:len(_KEY_BASE)]
_HMAC_KEY  = bytes(a ^ b for a, b in zip(_KEY_BASE, _xor_pad))

# -------------------------------------------------------------------
# Base de dados simulada : Normalmente estaria num servidor de base de dados, mas para simplicidade está embebida no código.
# -------------------------------------------------------------------
USERS = {
    "alice": "password123",
    "bob":   "letmein",
    "admin": "Tr0ub4dor&3",
}


# -------------------------------------------------------------------
# Geração e validação de tokens
# -------------------------------------------------------------------

def generate_token(username: str) -> str:
    """
    Gera um token de sessão assinado.

    """
    payload     = json.dumps({"user": username, "ts": int(time.time())}, separators=(",", ":"))
    payload_b64 = base64.b64encode(payload.encode()).decode()
    signature   = hmac.new(_HMAC_KEY, payload_b64.encode(), hashlib.md5).hexdigest()
    return f"{payload_b64}.{signature}"


def validate_token(token: str) -> str | None:
    """
    Valida o token e devolve o username se a assinatura for correcta.
    Devolve None se o token for inválido ou adulterado.
    """
    try:
        payload_b64, signature = token.rsplit(".", 1)
    except ValueError:
        return None

    expected = hmac.new(_HMAC_KEY, payload_b64.encode(), hashlib.md5).hexdigest()
    if not hmac.compare_digest(expected, signature):
        return None

    try:
        payload = json.loads(base64.b64decode(payload_b64).decode())
        return payload.get("user")
    except Exception:
        return None


# -------------------------------------------------------------------
# Rotas UI
# -------------------------------------------------------------------

@app.route("/", methods=["GET"])
def index():
    return render_template("login.html")


@app.route("/ui/login", methods=["POST"])
def ui_login():
    username = request.form.get("username", "")
    password = request.form.get("password", "")

    if USERS.get(username) == password:
        token = generate_token(username)
        resp  = make_response(redirect(url_for("dashboard")))
        resp.set_cookie("session_token", token, httponly=True)
        return resp

    return render_template("login.html", error="Credenciais inválidas")


@app.route("/dashboard", methods=["GET"])
def dashboard():
    token    = request.cookies.get("session_token", "")
    username = validate_token(token)
    if not username:
        return redirect(url_for("index"))
    return render_template("dashboard.html", username=username, token=token)


@app.route("/ui/logout", methods=["POST"])
def ui_logout():
    resp = make_response(redirect(url_for("index")))
    resp.delete_cookie("session_token")
    return resp


@app.route("/ui/admin", methods=["GET"])
def ui_admin():
    token    = request.cookies.get("session_token", "")
    username = validate_token(token)

    if not username:
        return render_template("login.html", error="Sessão inválida ou expirada")

    if username != "admin":
        return render_template("dashboard.html",
                               username=username,
                               token=token,
                               error="Acesso negado — não és administrador.")

    return render_template("admin.html", flag="CTF{hmac_md5_w34k_k3y_f0rg3d_t0k3n}")


# -------------------------------------------------------------------
# API JSON
# -------------------------------------------------------------------

@app.route("/login", methods=["POST"])
def login():
    data     = request.get_json(silent=True) or {}
    username = data.get("username", "")
    password = data.get("password", "")

    if USERS.get(username) == password:
        return jsonify({"status": "ok", "token": generate_token(username)})

    return jsonify({"status": "error", "message": "Credenciais inválidas"}), 401


@app.route("/profile", methods=["GET"])
def profile():
    token    = request.headers.get("X-Session-Token", "")
    username = validate_token(token)
    if username:
        return jsonify({"status": "ok", "user": username})
    return jsonify({"status": "error", "message": "Token inválido"}), 403


@app.route("/admin", methods=["GET"])
def admin():
    token    = request.headers.get("X-Session-Token", "")
    username = validate_token(token)

    if not username:
        return jsonify({"status": "error", "message": "Token inválido"}), 403

    if username != "admin":
        return jsonify({"status": "error", "message": "Acesso negado"}), 403

    return jsonify({
        "status": "ok",
        "message": "Bem-vindo ao painel de administração!",
        "flag": "CTF{hmac_md5_w34k_k3y_f0rg3d_t0k3n}"
    })


if __name__ == "__main__":
    print("[*] Servidor vulnerável em http://127.0.0.1:5000")
    print("[!] AVISO: aplicação intencionalmente vulnerável — Não utilize em produção.")
    app.run(debug=False, port=5000)