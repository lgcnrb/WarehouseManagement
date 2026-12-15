"""Built-in web server (user, 2026-11-19): HTTPS on the LAN, the app's users with per-user web access, the same stock
rules as the desktop (flow: issue to area only from the line-side store), CSRF guard, blind count, undo."""
import json
import ssl
import urllib.error
import urllib.request
from http.cookiejar import CookieJar
from urllib.parse import urlencode

import pytest
from sqlalchemy import select

from wms.db import init_db, make_engine, session_scope
from wms.models import Movement, Product, User
from wms.services import auth, catalog, counting, maintenance, stock


@pytest.fixture
def web(tmp_path):
    from wms.web.server import WebServer
    eng = make_engine(f"sqlite:///{tmp_path / 'w.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        auth.create_user(s, "admin", "Yönetici", "ADMIN", "admin12345")
        auth.create_user(s, "ali", "Ali Operatör", "OPERATOR", "parola1234", web_access=True)
        auth.create_user(s, "veli", "Veli", "OPERATOR", "parola1234")              # no web access
        pid = catalog.save_product(s, None, {"brand": "SKF", "code": "6204", "name": "Rulman"}).id
        for a in ("ANA:A1-1", "KUCUK:STOK"):
            stock.add_location(s, a)
        stock.set_product_addresses(s, pid, ["ANA:A1-1", "KUCUK:STOK"])
        lot = stock.receive(s, pid, 10, user="admin").batch
        stock.putaway(s, pid, 10, "ANA:GIRIS", "ANA:A1-1", batch=lot, user="admin")
        maintenance.save_machine(s, None, "Pres 3")
    changes = []
    srv = WebServer(eng, tmp_path / "data", port=0, host="127.0.0.1", on_change=lambda: changes.append(1))
    srv.start()
    yield srv, eng, pid, lot, changes
    srv.stop()
    eng.dispose()


class Client:
    def __init__(self, srv):
        self.base = f"https://127.0.0.1:{srv.port}"
        ctx = ssl.create_default_context()
        ctx.check_hostname, ctx.verify_mode = False, ssl.CERT_NONE                # self-signed (as on a phone)
        self.op = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ctx),
                                              urllib.request.HTTPCookieProcessor(CookieJar()))

    def req(self, path, data=None, headers=None, raw=False):
        hdr = {"Content-Type": "application/json", "X-WMS": "1"} if data is not None else {}
        hdr.update(headers or {})
        r = urllib.request.Request(self.base + path, data=None if data is None else json.dumps(data).encode(),
                                   headers=hdr, method="POST" if data is not None else "GET")
        try:
            with self.op.open(r, timeout=20) as resp:
                body = resp.read()
                return resp.status, (body if raw else json.loads(body)), resp.headers
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}"), e.headers


def test_team_messages_are_private_and_only_recipient_can_mark_read(web):
    srv, engine, _, _, _ = web
    with session_scope(engine) as s:
        veli = s.scalar(select(User).where(User.username == "veli"))
        veli.web_access = True
        target = veli.id
        auth.create_user(s, "observer", "Observer", "OPERATOR", "parola1234", web_access=True)
    sender, recipient = Client(srv), Client(srv)
    assert sender.req("/api/login", {"username": "ali", "password": "parola1234"})[0] == 200
    assert recipient.req("/api/login", {"username": "veli", "password": "parola1234"})[0] == 200
    assert sender.req("/api/w/user_message_send", {"recipient": target, "kind": "warning", "body": "Rafı kontrol et."})[0] == 200
    assert sender.req("/api/r/user_messages")[1]["items"] == []
    row, = sender.req("/api/r/user_messages?box=sent")[1]["items"]
    assert not row["read"]
    assert sender.req("/api/w/user_message_read", {"id": row["id"]})[0] == 400
    assert recipient.req("/api/r/shell")[1]["unread_messages"] == 1
    inbox, = recipient.req("/api/r/user_messages")[1]["items"]
    assert (inbox["kind"], inbox["body"], inbox["name"]) == ("warning", "Rafı kontrol et.", "Ali Operatör")
    assert recipient.req("/api/w/user_message_read", {"id": inbox["id"]})[0] == 200
    assert recipient.req("/api/r/shell")[1]["unread_messages"] == 0
    assert sender.req("/api/r/user_messages?box=sent")[1]["items"][0]["read"]
    reply = {"recipient": inbox["reply_from"], "kind": "note", "body": "Kontrol ettim.", "reply_to": inbox["id"]}
    assert recipient.req("/api/w/user_message_send", reply)[0] == 200
    found, = sender.req("/api/r/user_messages?" + urlencode({"q": "KONTROL", "kind": "note", "unread": "1"}))[1]["items"]
    assert found["quote"] == "Rafı kontrol et." and found["body"] == "Kontrol ettim."
    assert sender.req("/api/r/user_messages?box=conversation")[1]["items"] == []
    thread = sender.req(f"/api/r/user_messages?box=conversation&partner={target}")[1]["items"]
    assert [(item["id"], item["mine"]) for item in thread] == [(found["id"], False), (inbox["id"], True)]
    assert sender.req("/api/r/user_messages?box=notes")[1]["items"] == []
    assert recipient.req("/api/r/user_messages?box=notes")[1]["items"][0]["id"] == inbox["id"]
    observer = Client(srv)
    assert observer.req("/api/login", {"username": "observer", "password": "parola1234"})[0] == 200
    assert observer.req(f"/api/r/user_messages?box=conversation&partner={target}")[1]["items"] == []
    assert Client(srv).req("/api/r/user_messages?box=general")[0] == 401
    assert sender.req("/api/w/team_chat_send", {"body": "Ekip toplantısı saat 14.00."})[0] == 200
    general, = observer.req("/api/r/user_messages?box=general")[1]["items"]
    assert general["body"] == "Ekip toplantısı saat 14.00." and not general["mine"]
    assert sender.req("/api/r/user_messages?box=general")[1]["items"][0]["mine"]
    assert observer.req("/api/r/user_messages?box=notes")[1]["items"] == []
    assert sender.req("/api/w/user_conversation_read", {"partner": target, "through": found["id"]})[0] == 200
    later = {"recipient": inbox["reply_from"], "kind": "chat", "body": "Bir mesaj daha."}
    assert recipient.req("/api/w/user_message_send", later)[0] == 200
    assert sender.req("/api/w/user_conversation_read", {"partner": target, "through": found["id"]})[0] == 200
    assert sender.req("/api/r/shell")[1]["unread_messages"] == 1
    assert sender.req("/api/r/user_messages?box=notes")[1]["items"] == []


def test_label_preview_header_matches_the_configured_qr(web):
    from urllib.parse import unquote

    from wms.services import label_templates

    server, *_ = web
    server.label_preview = lambda template, item: b"preview"
    client = Client(server)
    assert client.req("/api/login", {"username": "ali", "password": "parola1234"})[0] == 200
    design = {**label_templates.PRESETS[0].to_json(), "qr_mode": "custom", "qr_text": "https://example.com/ç"}
    status, body, headers = client.req("/api/label_preview", {"design": design}, raw=True)
    assert status == 200 and body == b"preview"
    assert unquote(headers["X-Label-Payload"]) == design["qr_text"]
    assert unquote(headers["X-Label-Barcode"]) == "26110401010001"
    status, _, headers = client.req("/api/label_preview", {"design": design, "mode": "product"}, raw=True)
    assert status == 200 and headers["X-Label-Barcode"] == ""


def test_label_lists_report_totals_and_filter_parties_by_warehouse(web):
    from wms.services.label_content import label_selection

    server, engine, pid, lot, _ = web
    client = Client(server)
    assert client.req("/api/login", {"username": "ali", "password": "parola1234"})[0] == 200
    assert client.req("/api/op", {"op": "transfer", "product_id": pid, "qty": 3, "src": "ANA:A1-1",
                                 "batch": lot, "dst": "KUCUK:STOK"})[0] == 200
    for warehouse, location, qty in (("ANA", "ANA:A1-1", 7), ("KUCUK", "KUCUK:STOK", 3)):
        status, result, _ = client.req(f"/api/r/label_items?mode=lots&warehouse={warehouse}&summary=1")
        assert status == 200 and result["total"] == 1
        item, = result["items"]
        assert (item["location"], item["qty"], item["name"]) == (location, qty, "Rulman")
    with session_scope(engine) as session:
        rows, total = label_selection(session, "lots", limit=1)
        assert len(rows) == 1 and total == 2


def test_chat_attachment_permissions_and_general_unread_are_per_account(web):
    import base64
    from io import BytesIO

    from PIL import Image

    srv, engine, *_ = web
    with session_scope(engine) as s:
        receiver_id = auth.create_user(s, "file_reader", "File reader", "OPERATOR", "parola1234", web_access=True).id
        auth.create_user(s, "file_observer", "File observer", "OPERATOR", "parola1234", web_access=True)
    sender, recipient, observer = Client(srv), Client(srv), Client(srv)
    for client, username in ((sender, "ali"), (recipient, "file_reader"), (observer, "file_observer")):
        assert client.req("/api/login", {"username": username, "password": "parola1234"})[0] == 200
    text = {"name": "Raf notu.txt", "data": base64.b64encode(b"example text").decode()}
    assert sender.req("/api/w/user_message_send", {"recipient": receiver_id, "kind": "chat", "body": "",
                                                  "attachment": text})[0] == 200
    item, = recipient.req("/api/r/user_messages")[1]["items"]
    assert item["body"] == "" and item["attachment"]["name"] == text["name"]
    path = f"/api/chat_attachment?id={item['attachment']['id']}"
    assert observer.req(path)[0] == 404 and Client(srv).req(path)[0] == 401
    status, body, headers = recipient.req(path, raw=True)
    assert (status, body) == (200, b"example text")
    assert headers["Content-Type"] == "application/octet-stream"
    img = BytesIO()
    Image.new("RGB", (3, 3)).save(img, "PNG")
    photo = {"name": "Fotoğraf.png", "data": base64.b64encode(img.getvalue()).decode()}
    assert sender.req("/api/w/team_chat_send", {"body": "", "attachment": {**text, "name": "bad.png"}})[0] == 400
    assert sender.req("/api/w/team_chat_send", {"body": "Ekibin fotoğrafı", "attachment": photo})[0] == 200
    assert sender.req("/api/r/shell")[1]["unread_messages"] == 0
    assert recipient.req("/api/r/shell")[1]["chat_counts"] == {"general": 1, "private": 1, "notes": 0}
    row, = observer.req("/api/r/user_messages?box=general")[1]["items"]
    assert row["attachment"]["image"] and "data" not in row["attachment"]
    status, body, headers = observer.req(f"/api/chat_attachment?id={row['attachment']['id']}&preview=1", raw=True)
    assert (status, body) == (200, img.getvalue()) and headers["Content-Type"] == "image/png"
    assert observer.req("/api/w/team_chat_read", {"through": row["id"]})[0] == 200
    assert observer.req("/api/r/shell")[1]["unread_messages"] == 0
    assert recipient.req("/api/r/shell")[1]["unread_messages"] == 2


def test_chat_notification_feed_seeds_without_replay_and_keeps_private_targets(web):
    srv, engine, *_ = web
    from wms.services import user_messages

    with session_scope(engine) as s:
        writer_id = s.scalar(select(User.id).where(User.username == "ali"))
        reader_id = auth.create_user(s, "notify_reader", "Reader", "OPERATOR", "parola1234", web_access=True).id
        observer_id = auth.create_user(s, "notify_observer", "Observer", "OPERATOR", "parola1234", web_access=True).id
        user_messages.send_general(s, "ali", "Old message")
        user_messages.send(s, "ali", reader_id, "chat", "Old private")
    reader, observer = Client(srv), Client(srv)
    for client, name in ((reader, "notify_reader"), (observer, "notify_observer")):
        assert client.req("/api/login", {"username": name, "password": "parola1234"})[0] == 200
    assert Client(srv).req("/api/r/chat_notifications")[0] == 401
    path = "/api/r/chat_notifications"
    first = reader.req(path)[1]
    other = observer.req(path)[1]
    assert first["items"] == other["items"] == []
    with session_scope(engine) as s:
        user_messages.send_general(s, "ali", "New for everyone")
        user_messages.send(s, "ali", reader_id, "chat", "First")
        user_messages.send(s, "ali", reader_id, "chat", "Second")
        user_messages.send(s, "ali", observer_id, "chat", "Other conversation")
        user_messages.send_general(s, "notify_reader", "No notification for my own post")
    events = reader.req(path + "?" + urlencode(first["cursor"]))[1]
    assert [(row["channel"], row["text"], row["count"]) for row in events["items"]] == [
        ("general", "New for everyone", 1), (writer_id, "Second", 2)]
    assert reader.req(path + "?" + urlencode(events["cursor"]))[1]["items"] == []
    assert "Second" not in repr(observer.req(path + "?" + urlencode(other["cursor"]))[1]["items"])


def test_desktop_chat_notice_opens_the_sender_and_respects_sound(engine, monkeypatch):
    from PyQt6 import sip
    from PyQt6.QtWidgets import QApplication

    from wms.services import user_messages
    from wms.ui import chat_notify
    from wms.ui.base import Context
    from wms.ui.main_window import MainWindow

    with session_scope(engine) as s:
        user = auth.user_dict(auth.create_user(s, "notice_reader", "Reader", "OPERATOR", "parola1234"))
        writer = auth.create_user(s, "notice_writer", "Writer", "OPERATOR", "parola1234").id
        user_messages.send_general(s, "notice_writer", "Old")
    window = MainWindow(Context(engine, user), QApplication.instance())
    cards, played = [], []
    monkeypatch.setattr(window.toasts, "show", cards.append)
    monkeypatch.setattr(window.chat_desktop_alerts, "present", cards.append)
    monkeypatch.setattr(QApplication, "beep", lambda: played.append(True))
    monkeypatch.setattr(chat_notify, "sound_enabled", lambda: False)
    try:
        window._refresh_message_count()
        assert not cards and window.current != "chat"
        with session_scope(engine) as s:
            user_messages.send(s, "notice_writer", user["id"], "chat", "Private ping")
        window._refresh_message_count()
        private, = cards
        assert private.msg == "Private ping" and not played
        private.action[1]()
        assert window.current == "chat" and window.pages["chat"].panel.channel == writer
        monkeypatch.setattr(chat_notify, "sound_enabled", lambda: True)
        with session_scope(engine) as s:
            user_messages.send_general(s, "notice_writer", "General ping")
        window._refresh_message_count()
        window._refresh_message_count()
        assert len(cards) == 2 and played == [True]
        cards[-1].action[1]()
        assert window.pages["chat"].panel.channel == "general"
    finally:
        sip.delete(window)
        QApplication.processEvents()


def test_desktop_team_message_composer_and_inbox(engine):
    from PyQt6 import sip
    from PyQt6.QtWidgets import QApplication

    from wms.ui.base import Context
    from wms.ui.main_window import MainWindow
    from wms.ui.user_messages import TeamMessagesPanel

    with session_scope(engine) as s:
        author = auth.user_dict(auth.create_user(s, "sender", "Sender", "OPERATOR", "deneme1234"))
        target = auth.create_user(s, "receiver", "Receiver", "OPERATOR", "deneme1234").id
    ctx = Context(engine, author)
    window = MainWindow(ctx, QApplication.instance())
    window.chat_btn.click()
    assert window.current == "chat" and window.stack.currentWidget() is window.pages["chat"]
    sender = window.pages["chat"].panel
    assert sender.channel == "general"
    board = sender.board
    board.input.setPlainText("Küçük depoyu say")
    board.add.click()
    task, = board.data["items"]
    board.set_done(task["id"], True)
    assert board.data["items"] == []
    board.tabs.setCurrentIndex(2)
    assert board.data["items"][0]["completed_by"] == "Sender"
    sender.body.setPlainText("Ekip toplantısı")
    sender.send()
    assert sender.rows[0]["body"] == "Ekip toplantısı"
    sender.people.setCurrentRow(0)
    assert sender.channel == target and sender.heading.text() == "Receiver"
    assert board.isHidden()
    sender.kind.setCurrentIndex(sender.kind.findData("note"))
    sender.body.setPlainText("Raf notu")
    sender.send()
    assert sender.channel == target and sender.rows[0]["body"] == "Raf notu"
    receiver = TeamMessagesPanel(Context(engine, {"username": "receiver", "role": "OPERATOR"}))
    assert receiver.rows[0]["body"] == "Ekip toplantısı"
    receiver.notes.click()
    note, = receiver.rows
    assert note["body"] == "Raf notu" and not note["read"]
    receiver.mark_read(note["id"])
    assert receiver.rows[0]["read"]
    receiver.begin_reply(note)
    receiver.body.setPlainText("Notu aldım.")
    receiver.send()
    sender.load()
    assert (sender.rows[0]["quote"], sender.rows[0]["body"]) == ("Raf notu", "Notu aldım.")
    sip.delete(window)
    sip.delete(receiver)
    QApplication.processEvents()


def test_general_chat_board_shared_notes_and_task_completion(web):
    srv, engine, *_ = web
    with session_scope(engine) as s:
        auth.create_user(s, "board_reader", "Board reader", "OPERATOR", "deneme1234", web_access=True)
    writer, reader = Client(srv), Client(srv)
    assert Client(srv).req("/api/r/team_chat_board")[0] == 401
    assert writer.req("/api/login", {"username": "ali", "password": "parola1234"})[0] == 200
    assert reader.req("/api/login", {"username": "board_reader", "password": "deneme1234"})[0] == 200
    assert writer.req("/api/w/team_chat_entry_add", {"kind": "note", "body": "Raf etiketleri masada."})[0] == 200
    assert writer.req("/api/w/team_chat_entry_add", {"kind": "task", "body": "Eksik etiketleri bas."})[0] == 200
    assert writer.req("/api/w/team_chat_entry_add", {"kind": "task", "body": "x" * 501})[0] == 400
    note, = reader.req("/api/r/team_chat_board?view=notes")[1]["items"]
    task, = reader.req("/api/r/team_chat_board?view=tasks")[1]["items"]
    assert note["body"] == "Raf etiketleri masada." and task["body"] == "Eksik etiketleri bas."
    complete = "/api/w/team_chat_task_complete"
    assert reader.req(complete, {"id": note["id"], "done": True})[0] == 400
    assert reader.req(complete, {"id": task["id"], "done": True})[0] == 200
    assert writer.req(complete, {"id": task["id"], "done": True})[0] == 200
    assert writer.req("/api/r/team_chat_board?view=tasks")[1]["items"] == []
    done, = writer.req("/api/r/team_chat_board?view=completed")[1]["items"]
    assert done["completed_by"] == "Board reader" and done["completed_at"]
    assert writer.req(complete, {"id": task["id"], "done": False})[0] == 200
    assert reader.req("/api/r/team_chat_board?view=completed")[1]["items"] == []
    assert reader.req("/api/r/team_chat_board?view=tasks")[1]["items"][0]["id"] == task["id"]
    assert reader.req("/api/r/user_messages?box=general")[1]["items"] == []


def test_team_replies_are_scoped_and_message_search_covers_older_pages(engine):
    from wms.errors import DomainError
    from wms.services import user_messages as messages

    with session_scope(engine) as s:
        a = auth.create_user(s, "sender", "Selda Işık", "OPERATOR", "deneme1234").id
        b = auth.create_user(s, "receiver", "Receiver", "OPERATOR", "deneme1234").id
        c = auth.create_user(s, "bystander", "Bystander", "OPERATOR", "deneme1234").id
        messages.send(s, "sender", b, "warning", "Çıkış rafını gözden geçirin.")
        original, = messages.mailbox(s, "receiver", query="cikis ISIK", kind="warning", unread=True)["items"]
        for i in range(messages.PAGE_SIZE + 1):
            messages.send(s, "sender", b, "note", f"Not {i}")
        first_page = messages.mailbox(s, "receiver")
        assert first_page["next"] and all(row["id"] != original["id"] for row in first_page["items"])
        assert messages.mailbox(s, "receiver", query="cikis")["items"] == [original]
        assert messages.mailbox(s, "bystander", query="cikis")["items"] == []
        with pytest.raises(DomainError, match="bulunamadı"):
            messages.send(s, "receiver", c, "note", "Yanlış alıcı", reply_to=original["id"])
        with pytest.raises(DomainError, match="bulunamadı"):
            messages.send(s, "bystander", a, "note", "Yetkisiz yanıt", reply_to=original["id"])
        messages.send(s, "receiver", a, "note", "Kontrol tamam.", reply_to=original["id"])
        reply, = messages.mailbox(s, "sender")["items"]
        assert reply["quote"] == original["body"]
        assert messages.mailbox(s, "receiver", kind="warning", unread=True)["items"] == []


def test_team_reply_schema_upgrade_retains_existing_messages(engine):
    from wms.db import health_check, schema_version
    from wms.services import user_messages as messages

    with session_scope(engine) as s:
        auth.create_user(s, "sender", "Sender", "OPERATOR", "deneme1234")
        target = auth.create_user(s, "receiver", "Receiver", "OPERATOR", "deneme1234").id
        messages.send(s, "sender", target, "note", "Eski not")
    with engine.begin() as conn:
        conn.exec_driver_sql("ALTER TABLE user_message RENAME TO message_fixture")
        conn.exec_driver_sql("""
            CREATE TABLE user_message (
                id INTEGER PRIMARY KEY,
                sender_id INTEGER REFERENCES app_user(id) ON DELETE SET NULL,
                recipient_id INTEGER NOT NULL REFERENCES app_user(id) ON DELETE CASCADE,
                sender_name VARCHAR(80) NOT NULL, recipient_name VARCHAR(80) NOT NULL,
                kind VARCHAR(8) NOT NULL, body TEXT NOT NULL, created_at DATETIME NOT NULL, read_at DATETIME
            )
        """)
        conn.exec_driver_sql("INSERT INTO user_message SELECT id, sender_id, recipient_id, sender_name, recipient_name, "
                             "kind, body, created_at, read_at FROM message_fixture")
        conn.exec_driver_sql("DROP TABLE message_fixture")
        conn.exec_driver_sql("PRAGMA user_version = 37")
    init_db(engine, restore_trial=True)
    assert schema_version(engine) >= 38 and health_check(engine) == []
    with session_scope(engine) as s:
        msg, = messages.mailbox(s, "receiver")["items"]
        assert msg["body"] == "Eski not"


def test_stock_rows_filter_the_line_side_store(web):
    srv, engine, pid, _, _ = web
    with session_scope(engine) as session:
        stock.receive(session, pid, 3, "KUCUK", user="admin")
    client = Client(srv)
    assert client.req("/api/login", {"username": "ali", "password": "parola1234"})[0] == 200
    for warehouse, expected in (("", {"ANA": 10, "KUCUK": 3}), ("ANA", {"ANA": 10}), ("KUCUK", {"KUCUK": 3})):
        status, result, _ = client.req("/api/r/stock_rows?" + urlencode({"wh": warehouse, "q": "6204"}))
        assert status == 200
        assert {row["wh"]: row["qty"] for row in result["rows"]} == expected


def test_receiving_document_route_previews_without_receiving_stock(web, monkeypatch):
    import base64

    from test_receiving_document import example_pdf

    srv, _, pid, _, changes = web
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    client = Client(srv)
    assert client.req("/api/login", {"username": "ali", "password": "parola1234"})[0] == 200
    data = "data:application/pdf;base64," + base64.b64encode(example_pdf("6204")).decode()
    status, result, _ = client.req("/api/w/receive_document", {"file": data})
    assert status == 200
    assert [(r["id"], r["qty"]) for r in result["rows"]] == [(pid, 24)]
    assert result["ai_available"] is False
    assert result["ai_browser_url"] == "https://gemini.google.com/"
    corrected = '{"items":[{"code":"6204","qty":10,"unit":"adet","page":1}]}'
    status, pasted, _ = client.req("/api/w/receive_document", {"pasted": corrected, "doc_hash": result["doc_hash"]})
    assert status == 200 and pasted["doc_hash"] == result["doc_hash"]
    assert [(r["id"], r["qty"]) for r in pasted["rows"]] == [(pid, 10)]
    assert not changes


def test_web_receive_and_putaway_retry_return_original_movements(web):
    from uuid import uuid4

    srv, eng, pid, _, _ = web
    client = Client(srv)
    assert client.req("/api/login", {"username": "ali", "password": "parola1234"})[0] == 200
    receipt = {"product_id": pid, "qty": 7, "wh": "ANA", "request_id": uuid4().hex}
    assert client.req("/api/w/receive", {**receipt, "qty": "Infinity"})[0] == 400
    status, first, _ = client.req("/api/w/receive", receipt)
    assert status == 200
    assert client.req("/api/w/receive", receipt)[:2] == (200, first)
    assert client.req("/api/w/receive", {**receipt, "qty": 8})[0] == 400
    lot = first["lots"][0]["batch"]

    put = {"lot": lot, "to": "ANA:A1-1", "request_id": uuid4().hex}
    assert client.req("/api/w/putaway", {**put, "request_id": receipt["request_id"]})[0] == 400
    status, placed, _ = client.req("/api/w/putaway", put)
    assert status == 200
    assert client.req("/api/w/putaway", put)[:2] == (200, placed)
    with session_scope(eng) as s:
        shelf = stock.get_location(s, "ANA:A1-1")
        assert stock.balance(s, pid, shelf.id) == 17
        assert stock.verify_balances(s) == []


def test_receiving_document_excel_preview_and_receive_batch_commits_stock(web):
    import base64
    import io

    import openpyxl

    srv, engine, pid, _, changes = web
    client = Client(srv)
    assert client.req("/api/login", {"username": "ali", "password": "parola1234"})[0] == 200

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Model", "Description", "Q'TY", "Unit"])
    ws.append(["6204", "Bearing 6204", 15, "EA"])
    ws.append(["UNKNOWN-PART", "New Item", 4, "EA"])
    buf = io.BytesIO()
    wb.save(buf)
    data = "data:application/vnd.openxmlformats-officedocument.spreadsheetml.sheet;base64," + base64.b64encode(buf.getvalue()).decode()

    status, preview, _ = client.req("/api/w/receive_document", {"file": data, "filename": "packing.xlsx"})
    assert status == 200
    assert [(r["id"], r["qty"]) for r in preview["rows"]] == [(pid, 15.0)]
    assert len(preview["unmatched"]) == 1
    status, corrected, _ = client.req("/api/w/receive_document_row", {
        "name": "Bearing 6204", "code": "6204", "qty": "16", "unit": "adet",
    })
    assert status == 200
    assert (corrected["id"], corrected["qty"], corrected["doc_code"]) == (pid, 16, "6204")
    status, _, _ = client.req("/api/w/receive_document_row", {"code": "6204", "qty": "1,5", "unit": "adet"})
    assert status == 400
    assert not changes

    with session_scope(engine) as s:
        giris = stock.get_location(s, "ANA:GIRIS").id
        before = stock.balance(s, pid, giris)
    status, batch, _ = client.req("/api/w/receive_batch", {
        "wh": "ANA",
        "doc_ref": "PL-2026-01",
        "doc_hash": preview["doc_hash"],
        "items": [{"product_id": pid, "qty": 15}],
    })
    assert status == 200
    assert batch["count"] == 1
    assert len(batch["lots"]) == 1
    assert changes
    with session_scope(engine) as s:
        assert stock.balance(s, pid, stock.get_location(s, "ANA:GIRIS").id) == before + 15

    # Uploading the exact same Excel again flags duplicate on preview and blocks second commit
    status, dup_preview, _ = client.req("/api/w/receive_document", {"file": data, "filename": "packing.xlsx"})
    assert status == 200
    assert dup_preview["duplicate"] is not None
    assert dup_preview["duplicate"]["reason"] == "file"

    status, dup_err, _ = client.req("/api/w/receive_batch", {
        "wh": "ANA",
        "doc_ref": "PL-2026-01",
        "doc_hash": preview["doc_hash"],
        "items": [{"product_id": pid, "qty": 15}],
    })
    assert status == 400
    assert "daha önce" in dup_err["error"]
    with session_scope(engine) as s:
        assert stock.balance(s, pid, stock.get_location(s, "ANA:GIRIS").id) == before + 15


def test_mobile_operation_product_search_applies_scope_before_result_limit(web):
    srv, engine, pid, _, _ = web
    with session_scope(engine) as s:
        small = catalog.save_product(s, None, {"code": "6204-S", "name": "Rulman küçük depo"}).id
        stock.receive(s, small, 3, "KUCUK", user="admin")
    client = Client(srv)
    assert client.req("/api/login", {"username": "ali", "password": "parola1234"})[0] == 200
    status, rows, _ = client.req("/api/products?q=6204&operation=area_out&limit=1")
    assert status == 200
    assert [(row["id"], row["ana"], row["kucuk"]) for row in rows] == [(small, 0, 3)]
    status, rows, _ = client.req("/api/products?q=6204&operation=receive")
    assert status == 200 and {row["id"] for row in rows} == {pid, small}


def test_web_stock_correction_requires_admin_and_checks_lot_balance(web):
    srv, engine, pid, lot, changes = web
    with session_scope(engine) as s:
        s.scalar(select(User).where(User.username == "admin")).web_access = True
        stock.add_location(s, "ANA:B1-1")
    operator, admin = Client(srv), Client(srv)
    endpoint = f"/api/r/stock_correction?id={pid}"
    save = "/api/w/stock_correct"
    correction = {"id": pid, "address": "ANA:A1-1", "batch": lot,
                  "quantity": 6, "expected": 10, "reason": "Shelf check"}
    assert operator.req(endpoint)[0] == 401
    assert operator.req("/api/login", {"username": "ali", "password": "parola1234"})[0] == 200
    assert operator.req(endpoint)[0] == operator.req(save, correction)[0] == 400
    assert admin.req("/api/login", {"username": "admin", "password": "admin12345"})[0] == 200
    status, result, _ = admin.req(endpoint)
    assert status == 200
    locations = {row["address"]: row for row in result["locations"]}
    assert set(locations) == {"ANA:A1-1", "ANA:GIRIS", stock.SMALL_STOCK}
    assert locations["ANA:A1-1"]["lots"][0]["qty"] == 10
    assert locations[stock.SMALL_STOCK]["lots"] == []
    for invalid in ({"expected": 9}, {"reason": ""}, {"quantity": "nan"}, {"quantity": -1},
                    {"address": "ANA:KARANTINA"}, {"expiry": "2030-01-01"}, {"quantity": 10}):
        assert admin.req(save, dict(correction, **invalid))[0] == 400
    assert not changes
    status, result, _ = admin.req(save, correction)
    assert status == 200 and result["movement_id"]
    assert admin.req(save, correction)[0] == 400  # the old 10-unit snapshot cannot be saved twice
    assert admin.req(save, dict(correction, address=stock.SMALL_STOCK, batch=None, expected=0, quantity=2))[0] == 200
    assert len(changes) == 2
    with session_scope(engine) as s:
        rows = {row["location"]: row["qty"] for row in stock.stock_rows(s, pid)}
        assert rows == {"ANA:A1-1": 6, stock.SMALL_STOCK: 2}
        movement = s.get(Movement, result["movement_id"])
        assert (movement.ref, movement.user, movement.note, movement.qty) == (stock.CORRECTION_REF, "admin", "Shelf check", 4)


def test_part_quantities_show_separate_store_amounts_and_search_names(web):
    srv, eng, pid, _, _ = web
    with session_scope(eng) as s:
        stock.receive(s, pid, 3, "KUCUK", user="admin")
        stock.to_area(s, pid, 2, stock.SMALL_STOCK, user="admin")
        empty = catalog.save_product(s, None, {"name": "Stoksuz conta", "brand": "TEST", "code": "K-1"})
        inactive = catalog.save_product(s, None, {"name": "Pasif conta", "brand": "TEST", "code": "K-2"})
        empty_id = empty.id
        sku, empty_sku = s.get(Product, pid).sku, empty.sku
        catalog.deactivate_product(s, inactive.id, "Test")
    client = Client(srv)
    assert client.req("/api/r/part_quantities")[0] == 401
    assert client.req("/api/login", {"username": "ali", "password": "parola1234"})[0] == 200
    rows = client.req("/api/r/part_quantities")[1]
    assert rows == [
        {"id": pid, "name": "Rulman", "sku": sku, "main_qty": 10, "small_qty": 1, "photo_slots": []},
        {"id": empty_id, "name": "Stoksuz conta", "sku": empty_sku, "main_qty": 0, "small_qty": 0, "photo_slots": []},
    ]
    assert [row["id"] for row in client.req("/api/r/part_quantities?q=RULMAN")[1]] == [pid]
    assert client.req("/api/r/part_quantities?q=6204")[1] == []
    assert client.req("/api/r/part_quantities?q=SKF")[1] == []


def test_shared_part_stock_filters_and_page_size(web, monkeypatch):
    from wms.ui.base import Context
    from wms.ui.pages.stock import PartQuantitiesPage

    srv, eng, pid, _, _ = web
    with session_scope(eng) as s:
        category = catalog.save_category(s, None, "Rulmanlar", [], "RLM")
        cid = category.id
        part = s.get(Product, pid)
        part.category_id = cid
        part.name = "İğneli rulman"
        part.photo = "qa.jpg"
        part.ifs_request = "1-03-15-00000-01015"
        sku = part.sku
        stock.receive(s, pid, 3, "KUCUK", user="admin")
        s.add_all(Product(name=f"Yedek {i:02}", brand="TEST", code=f"DEMO-{i}", sku=f"TST-{i:04}") for i in range(40))

    client = Client(srv)
    endpoint = "/api/r/part_stock_catalog"
    assert client.req(endpoint)[0] == 401
    assert client.req("/api/login", {"username": "ali", "password": "parola1234"})[0] == 200
    first = client.req(endpoint)[1]
    last = client.req(endpoint + "?page=1000")[1]
    assert (first["page"], first["total"], len(first["rows"]), len(last["rows"]), last["page"]) == (0, 41, 40, 1, 1)
    filters = {"q": "igneli", "warehouse": "both", "category": cid, "brand": "SKF", "photo": "yes",
               "min_main": "10", "min_small": "2,5", "sort": "small"}
    result = client.req(endpoint + "?" + urlencode(filters))[1]
    assert result["total"] == 1 and result["categories"] == [[cid, "Rulmanlar"]]
    assert [(r["id"], r["main_qty"], r["small_qty"], r["photo_slots"]) for r in result["rows"]] == [(pid, 10, 3, [1])]
    assert result["rows"][0]["brand"] == "SKF" and result["rows"][0]["model"]
    assert (result["rows"][0]["ifs_code"], result["rows"][0]["ifs_state"]) == ("1-03-15-00000-01015", "pending")
    assert client.req(endpoint + "?q=1-03-15-00000-01015")[1]["total"] == 1
    assert "photos" not in result["rows"][0]
    assert client.req(endpoint + "?" + urlencode({"q": sku.lower()}))[1]["rows"][0]["id"] == pid
    assert client.req(endpoint + "?min_small=nan")[0] == 400
    assert client.req(endpoint + "?min_small=-1")[0] == 400
    assert client.req(endpoint + "?min_small=4")[1]["total"] == 0

    from types import SimpleNamespace
    from PyQt6.QtWidgets import QLabel
    from wms.ui.pages import stock as stock_page
    preferences = {}
    monkeypatch.setattr(stock_page, "QSettings", lambda *_: SimpleNamespace(
        value=preferences.get, setValue=preferences.__setitem__))
    page = PartQuantitiesPage(Context(eng, {"username": "admin", "role": "ADMIN"}))
    page.refresh()
    assert len(page._parts) == first["page_size"]
    page._move_page(1)
    assert [row["id"] for row in page._parts] == [row["id"] for row in last["rows"]]
    page.search.setText(filters["q"])
    page.warehouse.setCurrentIndex(page.warehouse.findData("both"))
    page.category.setCurrentIndex(page.category.findData(cid))
    page.brand.setCurrentIndex(page.brand.findData("SKF"))
    page.photo.setCurrentIndex(page.photo.findData("yes"))
    page.min_main.setValue(10)
    page.min_small.setValue(2.5)
    page.sort.setCurrentIndex(page.sort.findData("small"))
    assert [(r["id"], r["main_qty"], r["small_qty"]) for r in page._parts] == [(pid, 10, 3)]
    assert page._page == 0
    page._reset_filters()
    assert page._total == 41 and len(page._parts) == 40 and page.min_main.value() == 0
    def grid_size():
        grid = page._content.itemAt(0).widget()
        grid.reflow(1150)
        return grid.cols, grid.tiles[0].findChild(QLabel, "partCardPhoto").height()

    page.columns.setCurrentIndex(page.columns.findData("5"))
    cols, short = grid_size()
    assert cols == 5
    page.columns.setCurrentIndex(page.columns.findData("2"))
    cols, tall = grid_size()
    assert cols == 2 and tall > short
    page.photo_size.setCurrentIndex(page.photo_size.findData("small"))
    assert grid_size()[1] < tall and preferences == {"parts/columns": "2", "parts/photo_size": "small"}
    page.card_fields.set_selected({"ifs"}, emit=True)
    assert preferences["parts/card_fields"] == "ifs"
    tile = page._content.itemAt(0).widget().tiles[0]
    assert tile.findChild(QLabel, "partCardPhoto") is None
    assert any("1-03-15-00000-01015" in label.text() for label in tile.findChildren(QLabel))
    grid = page._content.itemAt(0).widget()
    grid.reflow(350)
    assert grid.cols == 1
    page.close()


def test_dashboard_period_bounds(web):
    client = Client(web[0])
    assert client.req("/api/login", {"username": "ali", "password": "parola1234"})[0] == 200
    for days in (7, 30, 90):
        status, dashboard, _ = client.req(f"/api/r/dashboard?days={days}&heat=KUCUK")
        assert status == 200
        assert len(dashboard["trend"]["labels"]) == days
    for days in (0, 91, 10**12):
        assert client.req(f"/api/r/dashboard?days={days}")[0] == 400


def test_dashboard_category_chart_renders_nonempty_data():
    import shutil
    import subprocess
    from pathlib import Path

    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is needed for the web chart regression")
    pages = Path(__file__).resolve().parents[1] / "wms/web/static/pages.js"
    script = """
const assert = require('node:assert/strict');
const source = require('node:fs').readFileSync(process.argv[1], 'utf8');
const chart = source.slice(source.indexOf('function donutChart('), source.indexOf('function hbars('));
const h = (tag, attrs, ...children) => ({ tag, attrs, children });
const svgEl = (tag, attrs) => ({ tag, attrs, children: [], append(child) { this.children.push(child); } });
const donut = new Function('h', 'svgEl', 'tr', 'fmt', chart + '\\nreturn donutChart;')(
  h, svgEl, String, String);
const tooltip = donut([['Bearings', 8], ['Belts', 2]]).children[0].children[0].children[0];
assert.equal(tooltip.textContent, 'Bearings: 8 (80%)');
"""
    subprocess.run([node, "-e", script, str(pages)], check=True, timeout=15)


def test_web_catalog_lists_ifs_and_second_photo(web, tmp_path, monkeypatch):
    import base64
    from io import BytesIO
    from PIL import Image

    srv, eng, pid, *_ = web
    monkeypatch.setattr(maintenance, "PHOTO_DIR", tmp_path / "images")
    with session_scope(eng) as s:
        s.scalar(select(User).where(User.username == "admin")).web_access = True
    admin, operator = Client(srv), Client(srv)
    assert admin.req("/api/login", {"username": "admin", "password": "admin12345"})[0] == 200
    assert operator.req("/api/login", {"username": "ali", "password": "parola1234"})[0] == 200
    assert operator.req("/api/r/picklists?tab=brand")[0] == 400
    add = {"kind": "brand", "action": "add", "name": "LST Marka"}
    assert admin.req("/api/w/picklist_edit", add)[1]["name"] == "LST Marka"
    product = {"id": pid, "brand": "LST Marka", "code": "6204", "name": "Rulman", "ifs": "1-02-123"}
    sku = admin.req("/api/w/product_save", product)[1]["sku"]
    assert not catalog.is_ifs(sku)
    with session_scope(eng) as s:
        assert s.get(Product, pid).ifs == "1-02-123"
    assert admin.req("/api/r/picklists?tab=brand&name=LST%20Marka")[1]["products"][0]["id"] == pid
    assert admin.req("/api/r/picklists?tab=quality")[1]["total"] >= 1

    image = BytesIO()
    Image.new("RGB", (12, 8), "blue").save(image, "PNG")
    body = {"id": pid, "slot": 2, "data": base64.b64encode(image.getvalue()).decode()}
    assert admin.req("/api/w/product_photo", body)[0] == 200
    assert admin.req("/api/w/product_photo", body)[0] == 200
    card = operator.req(f"/api/product?id={pid}")[1]
    assert card["photo_slots"] == [2] and "photos" not in card
    part = next(r for r in operator.req("/api/r/part_quantities")[1] if r["id"] == pid)
    assert part["photo_slots"] == [2] and "photos" not in part
    status, raw, headers = operator.req(f"/api/photo?id={pid}&slot=2", raw=True)
    assert status == 200 and headers["Content-Type"] == "image/jpeg" and raw.startswith(b"\xff\xd8")


def test_web_expiry_and_filtered_exports(web):
    from datetime import date
    from io import BytesIO
    from openpyxl import load_workbook
    from wms.services.web_pages import lot_label_items

    srv, eng, pid, _, _ = web
    with session_scope(eng) as s:
        s.scalar(select(User).where(User.username == "admin")).web_access = True
    admin = Client(srv)
    assert admin.req("/api/login", {"username": "admin", "password": "admin12345"})[0] == 200
    product = {"id": pid, "brand": "SKF", "code": "6204", "name": "Rulman", "has_expiry": True}
    assert admin.req("/api/w/product_save", product)[0] == 200
    assert admin.req(f"/api/r/receive_lookup?id={pid}")[1]["product"]["has_expiry"] is True
    receipt = {"product_id": pid, "qty": 2, "packages": 1, "expiry": "1999-12-31"}
    st, data, _ = admin.req("/api/w/receive", receipt)
    assert st == 200
    with session_scope(eng) as s:
        assert stock.lot_expiry(s, data["lots"][0]["batch"]) == date(1999, 12, 31)
        assert lot_label_items(s, data["lots"])[0]["expiry"] == "1999-12-31"
    assert admin.req("/api/w/product_save", {**product, "has_expiry": False})[0] == 200
    assert admin.req(f"/api/r/product_form?id={pid}")[1]["product"]["has_expiry"] is False
    assert admin.req("/api/w/receive", receipt)[0] == 400
    assert admin.req("/api/w/receive", {**receipt, "expiry": ""})[0] == 200
    st, blob, _ = admin.req("/api/x/movements?types=RECEIVE&user=admin", raw=True)
    assert st == 200
    book = load_workbook(BytesIO(blob), read_only=True)
    rows = list(book.active.values)[1:]
    book.close()
    assert len(rows) == 3 and all(row[10] == "admin" for row in rows)
    st, blob, _ = admin.req("/api/x/stock?wh=KUCUK", raw=True)
    assert st == 200
    book = load_workbook(BytesIO(blob), read_only=True)
    assert len(list(book.active.values)) == 1
    book.close()


def test_about_and_guide_web_access(web):
    srv, eng, *_ = web
    operator = Client(srv)
    assert operator.req("/api/guide")[0] == 401
    assert operator.req("/api/login", {"username": "ali", "password": "parola1234"})[0] == 200
    assert operator.req("/api/about")[0] == 403
    st, guide, headers = operator.req("/api/guide", raw=True)
    assert st == 200 and b"<html" in guide.lower()
    assert "default-src 'none'" in headers["Content-Security-Policy"]
    with session_scope(eng) as s:
        from wms.db import set_setting
        s.scalar(select(User).where(User.username == "admin")).web_access = True
        set_setting(s, "update_dir", str(srv.data_dir / "missing-updates"))
    admin = Client(srv)
    assert admin.req("/api/login", {"username": "admin", "password": "admin12345"})[0] == 200
    about = admin.req("/api/about")[1]
    assert about["schema"] >= 20 and about["version"] and "license" not in about
    assert about["github_username"] == "lgcnrb"
    assert about["author_url"] == "https://github.com/lgcnrb"
    assert about["project_url"] == "https://github.com/lgcnrb/WarehouseManagement"
    assert about["release_history"][0][0] == about["version"]
    assert "1.1.x" in dict(about["release_history"])
    from wms.about import COMPONENTS                         # the same list, tagline and copyright as the desktop
    assert [c[0] for c in about["components"]] == [c[0] for c in COMPONENTS]
    assert [x["key"] for x in about["legal"]] == ["terms", "privacy"] and all(x["tr"] and x["en"] for x in about["legal"])
    assert about["tagline"] and "© 2026" in about["copyright"] and str(srv.data_dir) not in str(about)
    assert admin.req("/api/about_update")[1] == {"state": "unavailable"}


def test_report_filter_and_pdf_match_web_report(web):
    from wms.ui.report_print import save_pdf

    srv, _, _, _, _ = web
    client = Client(srv)
    assert client.req("/api/login", {"username": "ali", "password": "parola1234"})[0] == 200
    from wms.db import session_scope
    with session_scope(srv.engine) as s:
        pid = s.scalar(select(Movement.product_id))
        stock.issue(s, pid, 1, "ANA:A1-1", user="ali", ref="Pres 3")
    query = "key=usage_summary&machine=Pres%203"
    assert client.req("/api/report?" + query)[1]["rows"]
    assert client.req("/api/report?" + query + "&product=99999")[1]["rows"] == []
    srv.report_pdf = save_pdf
    status, raw, headers = client.req("/api/report_pdf?" + query, raw=True)
    assert status == 200 and raw.startswith(b"%PDF")
    assert headers["Content-Disposition"].startswith("inline")


def test_product_spec_presets_and_units_round_trip(web):
    from wms.services.spec_presets import format_value

    srv, eng, *_ = web
    with session_scope(eng) as s:
        s.scalar(select(User).where(User.username == "admin")).web_access = True
    admin = Client(srv)
    assert admin.req("/api/login", {"username": "admin", "password": "admin12345"})[0] == 200
    form = admin.req("/api/r/product_form")[1]
    assert form["spec_presets"]["Servo motor"]["Gerilim"] == ["V"]
    assert form["spec_presets"]["Sensör"]["Kablo uzunluğu"] == ["m", "cm"]
    assert "PNP NO" in form["spec_choices"]["Çıkış tipi (PNP/NPN, NO/NC)"]
    specs = {"Gerilim": format_value("320", "V"), "Akım": format_value("10", "mA"),
             "Güç": format_value("0,75", "kW")}
    with pytest.raises(ValueError):
        format_value("320 V", "V")
    status, saved, _ = admin.req("/api/w/product_save", {"brand": "TEST", "code": "SERVO-320", "specs": specs})
    assert status == 200
    assert admin.req(f"/api/r/product_form?id={saved['id']}")[1]["product"]["specs"] == specs


def test_web_first_login_and_password_change(web):
    srv, eng, *_ = web
    with session_scope(eng) as s:
        auth.create_user(s, "yeni", "Yeni kullanıcı", "OPERATOR", "Gecici1234",
                         must_change=True, web_access=True)
    client = Client(srv)
    credentials = {"username": "yeni", "password": "Gecici1234"}
    status, result, headers = client.req("/api/login", credentials)
    assert status == 200 and result == {"must_change": True}
    assert "Set-Cookie" not in headers
    assert client.req("/api/me")[0] == 401
    assert client.req("/api/login", {**credentials, "new_password": "Kalici1234"})[0] == 200
    other = Client(srv)
    assert other.req("/api/login", {**credentials, "password": "Kalici1234"})[0] == 200     # same device: no question
    assert client.req("/api/password", {"password": "Kalici1234", "new_password": "SonParola1234"})[0] == 200
    assert client.req("/api/me")[0] == 200
    assert other.req("/api/me")[0] == 401


def test_login_requires_web_access_and_csrf_header(web):
    srv, eng, *_ = web
    c = Client(srv)
    assert c.req("/api/me")[0] == 401
    st, body, _ = c.req("/api/login", {"username": "veli", "password": "parola1234"})
    assert st == 403 and "web erişimi yok" in body["error"]
    st, body, _ = c.req("/api/login", {"username": "ali", "password": "yanlis-parola"})
    assert st == 400
    st, body, hdr = c.req("/api/login", {"username": "ali", "password": "parola1234"})
    assert st == 200 and body["username"] == "ali" and body["can"]["operate"]
    cookie = hdr["Set-Cookie"]
    assert "HttpOnly" in cookie and "Secure" in cookie and "SameSite=Strict" in cookie
    assert c.req("/api/me")[1]["full_name"] == "Ali Operatör"
    # a POST without the custom header (what a form on another site would send) is refused
    st, _, _ = c.req("/api/logout", {}, headers={"X-WMS": ""})
    assert st == 403
    with session_scope(eng) as s:
        assert {a.action for a in s.scalars(select(auth.AuditLog))} >= {"WEB_LOGIN", "WEB_LOGIN_DENIED"}


def test_flow_rule_operations_and_undo(web):
    srv, eng, pid, lot, changes = web
    c = Client(srv)
    c.req("/api/login", {"username": "ali", "password": "parola1234"})
    # issue to area straight from the main warehouse: refused (flow), nothing written
    st, body, _ = c.req("/api/scan", {"code": lot, "op": "area_out"})
    assert st == 400 and "küçük depo" in body["error"]
    st, body, _ = c.req("/api/op", {"op": "area_out", "product_id": pid, "qty": 1, "src": "ANA:A1-1", "batch": lot})
    assert st == 400
    # Move main → line-side: targets never contain the source
    st, src, _ = c.req("/api/scan", {"code": lot, "op": "transfer"})
    assert st == 200 and src["sources"][0]["location"] == "ANA:A1-1"
    tg = c.req(f"/api/targets?id={pid}&op=transfer&src=ANA:A1-1")[1]
    assert tg == ["KUCUK:STOK"]
    st, r, _ = c.req("/api/op", {"op": "transfer", "product_id": pid, "qty": 4, "src": "ANA:A1-1", "batch": lot,
                                 "dst": "KUCUK:STOK"})
    assert st == 200 and "KUCUK:STOK" in r["text"] and changes
    # now issue to area from the line-side store works
    srcs = c.req(f"/api/sources?id={pid}&op=area_out")[1]
    assert [x["location"] for x in srcs] == ["KUCUK:STOK"]
    status, warning, _ = c.req(f"/api/r/issue_warning?product_id={pid}&qty=2")
    assert status == 200 and warning == {"warning": ""}
    st, r, _ = c.req("/api/op", {"op": "area_out", "product_id": pid, "qty": 2, "src": "KUCUK:STOK",
                                 "batch": srcs[0]["batch"], "dst": stock.DEFAULT_AREA})
    assert st == 200
    # consume needs a machine from the list
    st, body, _ = c.req("/api/op", {"op": "issue", "product_id": pid, "qty": 1, "src": stock.DEFAULT_AREA, "machine": "x"})
    assert st == 400 and "Makine" in body["error"]
    st, r, _ = c.req("/api/op", {"op": "issue", "product_id": pid, "qty": 1, "src": stock.DEFAULT_AREA,
                                 "machine": "pres 3", "reason": "Arıza"})
    assert st == 200 and "Pres 3" in r["text"]
    # quick undo of the last one
    st, u, _ = c.req("/api/undo", {"movement_id": r["movement_id"]})
    assert st == 200
    with session_scope(eng) as s:
        area = stock.get_location(s, stock.DEFAULT_AREA).id
        assert stock.balance(s, pid, area) == 2
        assert stock.balance(s, pid, stock.get_location(s, "ANA:A1-1").id) == 6
        assert stock.verify_balances(s) == []
        users = {m.user for m in s.scalars(select(Movement).where(Movement.type.in_(("TRANSFER_OUT", "AREA_OUT"))))}
        assert users == {"ali"}                                                    # the web user is in the ledger
    # product info: no price, translated labels
    d = c.req(f"/api/product?id={pid}")[1]
    assert d["totals"]["KUCUK"] == 2 and d["totals"]["area"] == 2 and "price" not in d["product"]


def test_same_operation_retried_concurrently_is_recorded_once(web):
    from concurrent.futures import ThreadPoolExecutor
    from uuid import uuid4

    srv, eng, pid, lot, _ = web
    clients = [Client(srv), Client(srv)]
    for client in clients:                       # the second tab takes the session over (one place at a time)
        assert client.req("/api/login", {"username": "ali", "password": "parola1234", "takeover": True})[0] == 200
    data = {"request_id": uuid4().hex, "op": "transfer", "product_id": pid, "qty": 2,
            "src": "ANA:A1-1", "dst": "KUCUK:STOK", "batch": lot}
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(lambda c: c.req("/api/op", data), clients))
    assert [r[0] for r in responses] == [200, 200]
    assert responses[0][1] == responses[1][1]
    assert clients[0].req("/api/op", dict(data, qty=3))[0] == 400
    with session_scope(eng) as s:
        assert stock.balance(s, pid, stock.get_location(s, "ANA:A1-1").id) == 8
        assert stock.verify_balances(s) == []


def test_transfer_shelves_pick_exact_row_and_keep_fifo(web):
    srv, eng, pid, oldest, _ = web
    with session_scope(eng) as s:
        stock.add_location(s, "ANA:A0-1")
        stock.set_product_addresses(s, pid, ["ANA:A0-1", "ANA:A1-1", "KUCUK:STOK"])
        newer = stock.receive(s, pid, 3, user="admin").batch
        stock.putaway(s, pid, 3, "ANA:GIRIS", "ANA:A0-1", batch=newer, user="admin")
        stock.receive(s, pid, 2, user="admin")

    c = Client(srv)
    c.req("/api/login", {"username": "ali", "password": "parola1234"})
    status, rows, _ = c.req("/api/r/transfer_shelves?wh=ANA")
    assert status == 200
    assert [(r["location"], r["batch"], r["qty"]) for r in rows] == [
        ("ANA:A0-1", newer, 3), ("ANA:A1-1", oldest, 10),
    ]
    assert c.req("/api/r/transfer_shelves?wh=KUCUK")[:2] == (200, [])
    pick = f"/api/r/transfer_pick?id={pid}&location=ANA:A0-1&batch="
    status, selected, _ = c.req(pick + newer)
    assert status == 200
    assert (selected["product"]["id"], selected["location"], selected["lot"]) == (pid, "ANA:A0-1", newer)
    assert c.req(pick + oldest)[0] == 400
    assert c.req("/api/op", {"op": "transfer", "product_id": pid, "qty": 1, "src": "ANA:A0-1",
                            "batch": newer, "dst": "KUCUK:STOK"})[0] == 400
    assert c.req("/api/op", {"op": "transfer", "product_id": pid, "qty": 1, "src": "ANA:A1-1",
                            "batch": oldest, "dst": "KUCUK:STOK"})[0] == 200
    assert c.req("/api/r/transfer_shelves?wh=KUCUK")[1][0]["qty"] == 1


def test_terminals_choose_the_oldest_lot_across_shelves(web):
    from wms.models import Product
    from wms.ui.pages.terminal import TerminalPage

    srv, eng, pid, old_lot, _ = web
    with session_scope(eng) as s:
        stock.add_location(s, "ANA:A0-1")
        stock.set_product_addresses(s, pid, ["ANA:A0-1", "ANA:A1-1", "KUCUK:STOK"])
        newer = stock.receive(s, pid, 3, user="admin").batch
        stock.putaway(s, pid, 3, "ANA:GIRIS", "ANA:A0-1", batch=newer, user="admin")
        p = s.get(Product, pid)
        sku = p.sku
        assert TerminalPage._fifo(None, s, p, "issue", None)["batch"] == old_lot
    client = Client(srv)
    client.req("/api/login", {"username": "ali", "password": "parola1234"})
    status, result, _ = client.req("/api/scan", {"code": sku, "op": "issue"})
    assert status == 200
    assert [r["batch"] for r in result["sources"]] == [old_lot, newer]


def test_revoking_web_access_ends_the_session_and_blind_count(web):
    srv, eng, pid, lot, _ = web
    c = Client(srv)
    c.req("/api/login", {"username": "ali", "password": "parola1234"})
    with session_scope(eng) as s:
        cid = counting.open_counts(s, ["ANA:A1-1"], "admin")[0]
    counts = c.req("/api/counts")[1]
    assert [x["id"] for x in counts] == [cid]
    rows = c.req(f"/api/count?id={cid}")[1]
    assert rows and all("system" not in r for r in rows)                           # blind
    st, body, _ = c.req("/api/count", {"id": cid, "lines": []})
    assert st == 400
    data = {"id": cid, "request_id": "bcb7addd-0334-433c-9e8d-7bf9b4d527d3",
            "lines": [{"pid": x["pid"], "batch": x["batch"], "counted": 9} for x in rows]}
    st, r, _ = c.req("/api/count", data)
    assert st == 200 and r["diff"] == 1
    assert c.req("/api/count", data)[:2] == (200, r)
    assert c.req("/api/count", dict(data, lines=[dict(data["lines"][0], counted=8)]))[0] == 400
    with session_scope(eng) as s:
        u = s.scalar(select(User).where(User.username == "ali"))
        auth.update_user(s, u.id, u.full_name, u.role, True, "admin", web_access=False)
    assert c.req("/api/me")[0] == 401                                              # takes effect at once


def test_blind_count_checks_coverage_and_accepts_newly_found_products(web):
    srv, eng, pid, lot, _ = web
    c = Client(srv)
    c.req("/api/login", {"username": "ali", "password": "parola1234"})
    with session_scope(eng) as s:
        new = catalog.save_product(s, None, {"brand": "X", "code": "FOUND"}).id
        stock.receive(s, pid, 1, to_addr="ANA:A1-1", user="admin")
        cid = counting.open_counts(s, ["ANA:A1-1"], "admin")[0]
    rows = c.req(f"/api/count?id={cid}")[1]
    assert len(rows) == 2
    lines = [{"pid": pid, "batch": row["batch"], "counted": 10 if row["batch"] == lot else 1} for row in rows]
    assert c.req("/api/count", {"id": cid, "lines": [lines[0], lines[0]]})[0] == 400
    choices = c.req(f"/api/r/count_products?id={cid}")[1]
    assert any(row["pid"] == new for row in choices) and all("system" not in row for row in choices)
    found = {"pid": new, "batch": None, "counted": 2}
    assert c.req("/api/count", {"id": cid, "lines": [lines[0], found]})[0] == 400
    assert c.req("/api/r/count_scan?code=" + urllib.parse.quote(rows[0]["sku"] + "&&" + lot + "&3"))[1] == {
        "sku": rows[0]["sku"], "batch": lot, "qty": 3}
    status, result, _ = c.req("/api/count", {"id": cid, "lines": lines + [found]})
    assert status == 200 and result["diff"] == 1
    with session_scope(eng) as s:
        loc = stock.get_location(s, "ANA:A1-1")
        assert stock.balance(s, new, loc.id) == 0
        counting.approve(s, cid, "admin")
        assert stock.balance(s, new, loc.id) == 2


def test_field_scan_honors_package_quantity_and_numeric_supplier_code(web):
    srv, eng, pid, lot, _ = web
    client = Client(srv)
    client.req("/api/login", {"username": "ali", "password": "parola1234"})
    barcode = "86412345678901"
    with session_scope(eng) as s:
        sku = s.get(stock.Product, pid).sku
        catalog.link_barcode(s, barcode, pid)
    for code, expected_qty, expected_lot in [(f"{sku}&&{lot}&3", 3, lot), (barcode, None, "")]:
        status, row, _ = client.req("/api/scan", {"op": "issue", "code": code})
        assert status == 200 and row["product"]["id"] == pid
        assert row["label_qty"] == expected_qty and row["lot"] == expected_lot


def test_approved_ifs_is_searchable_and_scannable_during_count(web):
    srv, eng, pid, lot, _ = web
    client = Client(srv)
    client.req("/api/login", {"username": "ali", "password": "parola1234"})
    ifs = "1-02-03-00000-00001"
    barcode = "86412345678901"
    with session_scope(eng) as s:
        product = s.get(stock.Product, pid)
        catalog.save_product(s, pid, {**catalog.product_dict(product), "ifs": ifs})
        sku = product.sku
        catalog.link_barcode(s, barcode, pid)
        cid = counting.open_counts(s, ["ANA:A1-1"], "admin")[0]
    rows = client.req(f"/api/count?id={cid}")[1]
    assert [(row["sku"], row["ifs"], row["batch"]) for row in rows] == [(sku, ifs, lot)]
    for code in (ifs, sku, barcode):
        result = client.req("/api/r/count_scan?code=" + urllib.parse.quote(code))[1]
        assert result["sku"] == sku and result["batch"] is None
    stock_data = client.req("/api/r/stock_rows?q=" + urllib.parse.quote(ifs))[1]
    assert stock_data["rows"] and all(row["ifs"] == ifs for row in stock_data["rows"])


def test_static_files_headers_and_no_path_traversal(web):
    srv, *_ = web
    c = Client(srv)
    st, body, hdr = c.req("/", raw=True)
    assert st == 200 and b"app.js" in body
    assert "default-src 'self'" in hdr["Content-Security-Policy"] and hdr["X-Frame-Options"] == "DENY"
    assert c.req("/app.js", raw=True)[0] == 200
    for bad in ("/../server.py", "/%2e%2e/server.py", "/..%2fserver.py", "/static/../../db.py"):
        assert c.req(bad, raw=True)[0] == 404
    assert c.req("/api/nope")[0] == 404
    tr = c.req("/api/i18n", {"texts": ["Kaydet"]})[1]
    assert tr["map"]["Kaydet"]


def test_certificate_is_valid_and_reused(tmp_path):
    from wms.web import tls
    c1, k1, fp1 = tls.ensure(tmp_path)
    c2, k2, fp2 = tls.ensure(tmp_path)
    assert fp1 == fp2                                                              # not regenerated needlessly
    ctx = ssl.create_default_context(cafile=str(c1))                                # server certificate + local CA
    srv = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    srv.load_cert_chain(c1, k1)
    assert ctx.cert_store_stats()["x509"] == 2 and ctx.cert_store_stats()["x509_ca"] == 1


def test_silent_client_does_not_block_the_server(web):
    """A connection that never starts TLS must not stop others from being served (handshake per thread)."""
    import socket
    srv, *_ = web
    idle = socket.create_connection(("127.0.0.1", srv.port))               # connects, says nothing
    try:
        st, body, _ = Client(srv).req("/", raw=True)
        assert st == 200 and b"app.js" in body
    finally:
        idle.close()


def test_access_log_and_session_management(web):
    """Every sign-in (also failed / refused), operation and error goes to the access log with user, IP, device,
    status and duration; page files do not. The manager can see open sessions and end them (device must sign in again)."""
    from wms.services import web_log
    srv, eng, pid, lot, _ = web
    phone = Client(srv)
    phone.op.addheaders = [("User-Agent", "Mozilla/5.0 (Linux; Android 14) AppleWebKit Chrome/131.0 Mobile Safari/537.36")]
    phone.req("/api/login", {"username": "ali", "password": "yanlis"})                    # failed
    phone.req("/api/login", {"username": "veli", "password": "parola1234"})                # refused: no web access
    phone.req("/api/login", {"username": "ali", "password": "parola1234"})                 # ok
    phone.req("/app.js", raw=True)                                                          # page file: not logged
    phone.req("/api/op", {"op": "transfer", "product_id": pid, "qty": 2, "src": "ANA:A1-1", "batch": lot,
                          "dst": "KUCUK:STOK"})
    phone.req("/api/op", {"op": "area_out", "product_id": pid, "qty": 1, "src": "ANA:A1-1", "batch": lot})  # refused
    sess = srv.list_sessions()
    assert len(sess) == 1 and sess[0]["username"] == "ali" and sess[0]["device"] == "Android · Chrome"
    assert sess[0]["ip"] == "127.0.0.1" and "uid" not in sess[0] and len(sess[0]["sid"]) == 16
    assert srv.kick(sess[0]["sid"], "admin") == 1 and srv.list_sessions() == []
    assert phone.req("/api/me")[0] == 401                                                   # signed out remotely
    srv.flush_log()
    with session_scope(eng) as s:
        rows = web_log.query(s)
        acts = [r["action"] for r in reversed(rows)]
        assert acts[:3] == ["LOGIN_FAILED", "LOGIN_DENIED", "LOGIN"]
        assert "OP_TRANSFER" in acts and "SESSION_ENDED" in acts and not any("app.js" in r["path"] for r in rows)
        op = next(r for r in rows if r["action"] == "OP_TRANSFER")
        assert op["status"] == 200 and "KUCUK:STOK" in op["detail"] and op["username"] == "ali"
        bad = next(r for r in rows if r["action"] == "OP_AREA_OUT")
        assert bad["status"] == 400 and "küçük depo" in bad["detail"]
        assert {r["device"] for r in rows if r["username"] == "ali"} == {"Android · Chrome"}
        assert [r["action"] for r in web_log.query(s, kind="logins")][::-1][:3] == ["LOGIN_FAILED", "LOGIN_DENIED", "LOGIN"]
        assert all(r["status"] >= 400 for r in web_log.query(s, kind="errors"))
        from datetime import datetime, timedelta
        sm = web_log.summary(s, datetime.now() - timedelta(hours=1))
        assert sm["operations"] == 1 and sm["failed_logins"] == 2 and sm["users"] >= 2


def test_access_log_retention_and_device_names(tmp_path):
    from datetime import datetime, timedelta
    from wms.services import web_log
    eng = make_engine(f"sqlite:///{tmp_path / 'r.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        web_log.write(s, [{"ts": datetime.now() - timedelta(days=web_log.RETENTION_DAYS + 1), "action": "LOGIN"},
                          {"action": "LOGIN"}])
    with session_scope(eng) as s:
        assert web_log.prune(s) == 1 and len(web_log.query(s)) == 1
    ua = {"Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit Version/17.0 Mobile Safari/604.1": "iPhone · Safari",
          "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0 Safari/537.36 Edg/131.0": "Windows · Edge",
          "Python-urllib/3.13": "Python-urllib"}
    assert {k: web_log.device_name(k) for k in ua} == ua


def test_web_admin_page_shows_and_ends_sessions(tmp_path, monkeypatch):
    """Web server page: status, a phone's session (IP / device), remote sign-out, the access log (no registry writes:
    on / port are patched)."""
    from unittest.mock import Mock
    from PyQt6.QtWidgets import QApplication
    from wms.ui import web_control
    from wms.ui.base import Context
    from wms.ui.pages.web_admin import WebAdminPage
    from wms.web import tls
    app = QApplication.instance() or QApplication([])
    eng = make_engine(f"sqlite:///{tmp_path / 'a.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        auth.create_user(s, "admin", "Yönetici", "ADMIN", "admin12345", web_access=True)
        admin = auth.user_dict(s.scalar(select(User).where(User.username == "admin")))
    monkeypatch.setattr(web_control.WebControl, "enabled", staticmethod(lambda: True))
    monkeypatch.setattr(web_control.WebControl, "port", staticmethod(lambda: 0))
    monkeypatch.setattr(web_control, "DATA_DIR", tmp_path)
    ip = "192.168.50.20"
    monkeypatch.setattr(tls, "local_names", lambda: ("PC", ["PC", "localhost"], ["127.0.0.1", ip]))
    monkeypatch.setattr(tls, "lan_address", lambda: ip)
    qr = Mock(wraps=web_control.qr_pixmap)
    monkeypatch.setattr(web_control, "qr_pixmap", qr)
    ctl = web_control.WebControl(eng)
    ctl.apply()
    try:
        assert ctl.running
        page = WebAdminPage(Context(eng, admin))
        page.show()
        page.refresh()
        assert page.k_state.value.text() == "Açık" and page.start_btn.text() == "Durdur"
        qr.assert_called_with(f"https://{ip}:{ctl.server.port}", 120)
        assert f"https://PC:{ctl.server.port}" in page.addr.text()
        phone = Client(ctl.server)
        phone.req("/api/login", {"username": "admin", "password": "yanlis"})
        phone.req("/api/login", {"username": "admin", "password": "admin12345"})
        page.tick()
        assert page.sess.rowCount() == 1 and page.k_sess.value.text() == "1"
        assert page.k_fail.value.text() == "1"
        page.sess.selectRow(0)
        page.kick_selected()
        assert phone.req("/api/me")[0] == 401 and page.sess.rowCount() == 0
        page.kind.set_current("all")
        acts = {page.log.item(r, 4).text() for r in range(page.log.rowCount())}
        assert {"Giriş", "Hatalı giriş", "Oturum yönetici tarafından kapatıldı"} <= acts
        with session_scope(eng) as s:
            assert s.scalar(select(auth.AuditLog).where(auth.AuditLog.action == "WEB_SESSION_END")) is not None
        page.close()
        app.processEvents()
    finally:
        ctl.stop()
        eng.dispose()


def test_full_ui_pages_follow_roles_and_never_send_money(web):
    """The full web UI (same menu as the desktop): dashboard, stock, movements, products, reports (+ Excel), all
    without price / value; the menu and the operations follow the role."""
    srv, eng, pid, lot, _ = web
    with session_scope(eng) as s:
        auth.create_user(s, "izleyici", "İzleyici", "VIEWER", "parola1234", web_access=True)
        from wms.models import Product
        s.get(Product, pid).price = 123.45
    c = Client(srv)
    me = c.req("/api/login", {"username": "ali", "password": "parola1234"})[1]
    keys = [n["key"] for n in me["nav"]]
    assert keys == ["dashboard", "stock", "part_quantities", "operations", "area_ops", "terminal", "stock_adjust"]
    assert {n["group"] for n in me["nav"][3:]} == {"Depo işlemleri"}
    blobs = {}
    for path in ("/api/dashboard", "/api/stock?q=rulman", "/api/r/part_quantities", "/api/movements?days=30", "/api/catalog",
                 f"/api/product?id={pid}", "/api/reports"):
        st, body, _ = c.req(path)
        assert st == 200, path
        blobs[path] = json.dumps(body, ensure_ascii=False)
    for r in c.req("/api/reports")[1]:
        st, body, _ = c.req(f"/api/report?key={r['key']}")
        assert st == 200, r["key"]
        assert all(col["kind"] != "money" for col in body["columns"])
        blobs[r["key"]] = json.dumps(body, ensure_ascii=False)
    leaks = {k: n for k, v in blobs.items() for n in ("123.45", "123,45", '"price"', "₺") if n in v}
    assert leaks == {}
    assert '"value"' not in blobs["/api/dashboard"].split('"critical"')[0]       # the stock value KPI is not sent
    assert c.req("/api/report?key=stock_value")[0] == 400                    # cost reports are not offered
    st, xl, hdr = c.req("/api/report_xlsx?key=usage_summary", raw=True)
    assert st == 200 and xl[:2] == b"PK" and "attachment" in hdr["Content-Disposition"]
    stock_rows = c.req("/api/stock")[1]
    assert stock_rows["count"] >= 1 and stock_rows["rows"][0]["location"] == "ANA:A1-1"
    v = Client(srv)
    me = v.req("/api/login", {"username": "izleyici", "password": "parola1234"})[1]
    assert [n["key"] for n in me["nav"]] == ["dashboard", "stock", "part_quantities", "reservations", "movements",
                                             "reports", "equipment", "products", "locations", "machines"]
    st, body, _ = v.req("/api/op", {"op": "transfer", "product_id": pid, "qty": 1, "src": "ANA:A1-1", "batch": lot,
                                    "dst": "KUCUK:STOK"})
    assert st == 400 and "Yetkiniz yok" in body["error"]                       # the service refuses, not only the menu


def test_web_menu_matches_desktop_for_every_role():
    from wms.config import ROLES, can
    from wms.navigation import NAV, SECTION_OF, hosted_for
    from wms.services import web_views
    from wms.navigation import pages_for
    for role in ROLES:
        mine = set(pages_for({"role": role, "pages": None}))
        assert web_views.nav(role) == [
            {"key": key, "title": title, "group": SECTION_OF[key]} for key, title, _, perm, _, _ in NAV
            if (perm is None or can(role, perm)) and key in mine
            and key not in hosted_for({"role": role, "pages": None})]


def test_web_admin_settings_sessions_and_backup(web):
    from wms.db import get_setting, inspect_backup
    srv, eng, *_ = web
    operator, admin = Client(srv), Client(srv)
    assert operator.req("/api/login", {"username": "ali", "password": "parola1234"})[0] == 200
    with session_scope(eng) as s:
        s.scalar(select(User).where(User.username == "admin")).web_access = True
    assert admin.req("/api/login", {"username": "admin", "password": "admin12345"})[0] == 200
    for path, body in [("/api/r/settings", None), ("/api/r/access_log", None), ("/api/web_admin", None),
                       ("/api/stock_audit", None), ("/api/backup", {}), ("/api/end_sessions", {"all": True}),
                       ("/api/w/setting_save", {"key": "company_name", "value": "B"})]:
        assert operator.req(path, body)[0] in (400, 403)
    assert admin.req("/api/w/setting_save", {"key": "company_name", "value": "  A   B "})[1]["value"] == "A B"
    assert admin.req("/api/r/settings")[1]["company_name"] == "A B"
    with session_scope(eng) as s:
        assert get_setting(s, "company_name") == "A B"
    for key, value in [("warning_factor", "nan"), ("expiry_warn_days", 366), ("session_idle_min", -1),
                       ("report_weekday", 7), ("mail_pass", "invalid")]:
        assert admin.req("/api/w/setting_save", {"key": key, "value": value})[0] == 400
    assert "mail_pass" not in admin.req("/api/r/settings")[1]
    assert "rows" in admin.req("/api/stock_audit")[1]
    st, backup, _ = admin.req("/api/backup", {})
    assert st == 200 and inspect_backup(srv.data_dir / "backups" / "manual" / backup["file"])["users"] == 3
    sessions = admin.req("/api/web_admin")[1]["sessions"]
    target = next(x for x in sessions if x["username"] == "ali")
    assert admin.req("/api/end_sessions", {})[0] == 400
    assert admin.req("/api/end_sessions", {"sid": target["sid"]})[1]["ended"] == 1
    assert operator.req("/api/me")[0] == 401
    srv.flush_log()
    assert any(r["action"] == "SESSION_ENDED" for r in admin.req("/api/r/access_log?kind=logins")[1]["rows"])


def test_full_web_ui_write_actions_follow_the_same_rules(web):
    """Every page's writes through HTTPS: receive → labels PDF → putaway → address move → undo with a reason; counts,
    reservations, locations, products (price untouched), categories, rules, machines, users, exports — each one
    refused for a role that may not do it, and the ledger stays consistent."""
    import io
    import openpyxl
    from PyQt6.QtWidgets import QApplication
    from wms.models import Product
    from wms.ui import web_control
    QApplication.instance() or QApplication([])
    srv, eng, pid, lot, _ = web
    srv.label_pdf = web_control.render_labels
    with session_scope(eng) as s:
        auth.update_user(s, s.scalar(select(User).where(User.username == "admin")).id, "Yönetici", "ADMIN", True,
                         "admin", must_change=False, web_access=True)
        auth.create_user(s, "muh", "Mühendis", "ENGINEER", "parola1234", web_access=True)
        s.get(Product, pid).price = 77.5
    adm, op, muh = Client(srv), Client(srv), Client(srv)
    adm.req("/api/login", {"username": "admin", "password": "admin12345"})
    op.req("/api/login", {"username": "ali", "password": "parola1234"})
    muh.req("/api/login", {"username": "muh", "password": "parola1234"})
    w = lambda c, name, data: c.req("/api/w/" + name, data)
    r = lambda c, name, q="": c.req(f"/api/r/{name}?{q}")
    # receive (operator) → labels PDF → putaway → address move → undo with a reason
    st, res, _ = w(op, "receive", {"product_id": pid, "qty": 3, "packages": 2, "wh": "ANA"})      # an old open page
    assert st == 400 and "Sayfayı yenileyin" in res["error"]
    with session_scope(eng) as s:
        assert stock.receiving_lots(s) == []                                        # never fewer than what was meant
    st, res, _ = w(op, "receive", {"product_id": pid, "qty": 3, "wh": "ANA"})
    assert st == 200 and len(res["lots"]) == 1, res
    st, pdf, hdr = op.req("/api/labels_pdf", {"lots": res["lots"]}, raw=True)
    templates = op.req("/api/r/label_templates")[1]
    design = {**templates[0]["design"], "name": "Saha etiketi"}
    assert op.req("/api/w/label_template_save", {"design": design})[1]["name"] == "Saha etiketi"
    assert next(t for t in op.req("/api/r/label_templates")[1] if t["current"])["name"] == "Saha etiketi"
    job_id = op.req("/api/r/label_jobs")[1][0]["id"]
    replay_status, replay_pdf, _ = op.req("/api/labels_pdf", {"job_id": job_id}, raw=True)
    assert replay_status == 200 and replay_pdf.startswith(b"%PDF")
    assert st == 200 and pdf[:4] == b"%PDF" and hdr["Content-Type"] == "application/pdf"
    new_lot = res["lots"][0]["batch"]
    look = r(op, "putaway_lookup", f"lot={new_lot}")[1]
    assert look["qty"] == 3 and look["targets"] == ["ANA:A1-1"]
    assert w(op, "putaway", {"lot": new_lot, "to": "ANA:A1-1"})[0] == 200
    st, mv, _ = w(op, "addr_move", {"from": "ANA:A1-1", "to": "KUCUK:STOK",
                                    "items": [{"product_id": pid, "batch": lot, "qty": 2}]})
    assert st == 200, mv
    assert w(op, "cancel", {"movement_id": mv["movement_id"], "reason": "uydurma"})[0] == 400
    assert w(op, "cancel", {"movement_id": mv["movement_id"], "reason": "Yanlış adres / raf", "note": "test"})[0] == 200
    with session_scope(eng) as s:
        assert stock.balance(s, pid, stock.get_location(s, "KUCUK:STOK").id) == 0
        assert stock.verify_balances(s) == []
    # counts: engineer opens, operator counts blind, admin approves
    assert w(op, "count_open", {"addrs": ["ANA:A1-1"]})[0] == 400                    # operator may not open
    assert w(muh, "count_open", {"addrs": ["ANA:A1-1"]})[0] == 200
    ov = r(op, "count_overview")[1]
    assert "shelves" not in ov and "review" not in ov                               # operator: blind count only
    cid = ov["open"][0]["id"]
    rows = op.req(f"/api/count?id={cid}")[1]
    op.req("/api/count", {"id": cid, "lines": [{"pid": x["pid"], "batch": x["batch"], "counted": 1} for x in rows]})
    rev = r(adm, "count_overview")[1]["review"]
    assert rev and w(adm, "count_approve", {"id": rev[0]["id"]})[0] == 200
    # reservations (plan: engineer / admin)
    assert w(op, "reservation_create", {"product_id": pid, "qty": 1, "work_order": "ie-1"})[0] == 400
    st, rv, _ = w(muh, "reservation_create", {"product_id": pid, "qty": 1, "work_order": "ie-1", "machine": "Pres 3"})
    assert st == 200 and w(muh, "reservation_status", {"id": rv["id"], "status": "IPTAL"})[0] == 200
    # locations, products (price untouched), categories, rules, machines
    status, small_rows, _ = adm.req("/api/r/locations?wh=KUCUK")
    assert status == 200 and len(small_rows) == 1
    assert small_rows[0]["full"] == "KUCUK:STOK" and not small_rows[0]["editable"]
    assert small_rows[0]["kind_name"] == "Rafsız stok alanı"
    assert w(op, "location_add", {"full": "ANA:B1-1"})[0] == 400
    assert w(adm, "location_add", {"full": "ANA:B1-1"})[0] == 200
    assert w(adm, "location_generate", {"wh": "KUCUK", "rows": "Z", "bays": 2, "levels": 1})[0] == 400
    assert w(adm, "location_generate", {"wh": "ANA", "rows": "Z", "bays": 2, "levels": 1})[0] == 200
    form = r(adm, "product_form", f"id={pid}")[1]
    assert "price" not in form["product"] and form["can_edit"]
    st, duplicates, _ = r(adm, "product_matches", "id=0&category_id=0&code=" + form["product"]["code"]
                          + "&brand=" + form["product"]["brand"])
    assert st == 200 and duplicates and duplicates[0]["duplicate"]
    assert r(op, "product_matches", "id=0&category_id=0&code=6204")[0] != 200
    body = {**{k: form["product"][k] for k in ("brand", "code", "unit", "description", "supplier")}, "id": pid,
            "name": "Rulman 6204", "addresses": ["ANA:A1-1", "KUCUK:STOK"], "rules": {"ANA": {"min": 2, "max": 9}},
            "barcodes": ["8690000000099"], "alternatives": []}
    assert w(op, "product_save", body)[0] == 400
    assert w(adm, "product_save", body)[0] == 200
    with session_scope(eng) as s:
        p = s.get(Product, pid)
        assert p.price == 77.5 and p.name == "Rulman 6204" and catalog.barcodes_of(s, pid) == ["8690000000099"]
        assert stock.get_rules(s)[(pid, "ANA")] == (2, 9)
    st, cat, _ = w(adm, "category_save", {"name": "Kayış", "prefix": "KYS", "fields": "Uzunluk | sayı | mm"})
    assert st == 200 and w(adm, "category_delete", {"id": cat["id"]})[0] == 200
    assert w(adm, "rule_set", {"product_id": pid, "wh": "KUCUK", "min": 1, "max": 3})[0] == 200
    st, mc, _ = w(adm, "machine_save", {"name": "Pres 4", "line": "Hat 1", "station": "S1"})
    assert st == 200 and w(adm, "machine_parts_set", {"id": mc["id"], "product_ids": [pid]})[0] == 200
    assert r(adm, "machine_parts", f"id={mc['id']}")[1][0]["product_id"] == pid
    # users (admin only)
    assert w(muh, "user_create", {"username": "yeni", "full_name": "Yeni", "role": "OPERATOR"})[0] == 400
    st, nu, _ = w(adm, "user_create", {"username": "yeni", "full_name": "Yeni", "role": "OPERATOR", "web_access": True})
    assert st == 200 and len(nu["password"]) >= 8
    assert w(adm, "user_reset", {"id": nu["id"]})[0] == 200
    assert w(adm, "user_update", {"id": nu["id"], "full_name": "Yeni K", "role": "VIEWER", "active": True})[0] == 200
    assert w(adm, "user_delete", {"id": nu["id"]})[0] == 200
    # exports (no price column), audit / users only with their permission, CSRF guard on page writes too
    for name in ("stock", "movements", "products"):
        st, x, _ = adm.req(f"/api/x/{name}", raw=True)
        assert st == 200 and x[:2] == b"PK"
    ws = openpyxl.load_workbook(io.BytesIO(adm.req("/api/x/products", raw=True)[1])).active
    assert "Fiyat" not in [c.value for c in ws[1]]
    assert r(adm, "audit")[0] == 200 and r(op, "audit")[0] == 400
    assert r(op, "users")[0] == 400 and r(op, "nope")[0] == 404
    assert adm.req("/api/w/receive", {"product_id": pid}, headers={"X-WMS": ""})[0] == 403
    with session_scope(eng) as s:
        assert stock.verify_balances(s) == []


def test_web_look_is_generated_from_the_desktop():
    """meta.js (icons, page titles / subtitles / help, movement colours, data words) and theme.css (light / dark
    palettes) come from the desktop UI: run tools/web_meta.py after changing it (user, 2026-11-20: "tam olarak aynısı")."""
    import importlib.util
    from pathlib import Path
    from PyQt6.QtWidgets import QApplication
    QApplication.instance() or QApplication([])
    root = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location("web_meta", root / "tools" / "web_meta.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    js, css = mod.build()
    static = root / "wms" / "web" / "static"
    assert (static / "meta.js").read_text(encoding="utf-8") == js, "run: python tools/web_meta.py"
    assert (static / "theme.css").read_text(encoding="utf-8") == css, "run: python tools/web_meta.py"
    html = (static / "index.html").read_text(encoding="utf-8")
    assert all(f in html for f in ("theme.css", "meta.js", "app.js", "pages.js", "boot.js", "manifest.webmanifest"))


def test_pwa_manifest_and_mobile_meta(web):
    client = Client(web[0])
    status, raw, headers = client.req("/manifest.webmanifest", raw=True)
    assert status == 200
    assert "application/manifest+json" in headers["Content-Type"]
    manifest = json.loads(raw.decode("utf-8"))
    assert manifest["display"] == "standalone"
    assert manifest["start_url"] == "/"
    assert any(ic.get("src") == "icon.svg" for ic in manifest.get("icons", []))


def test_web_forgot_password_requires_admin_and_resets_user(web):
    srv, eng, *_ = web
    client = Client(srv)
    # Non-admin operator cannot reset another user's password
    st, _, _ = client.req("/api/forgot_password", {
        "target_username": "ali", "admin_username": "ali", "admin_password": "parola1234", "new_password": "TempPass99",
    })
    assert st == 401
    # Wrong admin password rejected
    st, _, _ = client.req("/api/forgot_password", {
        "target_username": "ali", "admin_username": "admin", "admin_password": "wrong-password", "new_password": "TempPass99",
    })
    assert st == 401
    # Valid admin credentials reset target user's password with must_change=True
    st, res, _ = client.req("/api/forgot_password", {
        "target_username": "ali", "admin_username": "admin", "admin_password": "admin12345", "new_password": "TempPass99",
    })
    assert st == 200 and res["username"] == "ali"
    # Old password no longer works; new temporary password prompts must_change
    assert client.req("/api/login", {"username": "ali", "password": "parola1234"})[0] == 400
    st, body, _ = client.req("/api/login", {"username": "ali", "password": "TempPass99"})
    assert st == 200 and body.get("must_change") is True
    # Changing password completes login
    st, me, _ = client.req("/api/login", {"username": "ali", "password": "TempPass99", "new_password": "NewPass1234"})
    assert st == 200 and me["username"] == "ali"
    # Movements endpoint handles days=0 with empty start/end ("Tümü" quick range)
    st, mv, _ = client.req("/api/r/movements?days=0&start=&end=")
    assert st == 200 and isinstance(mv["rows"], list) and len(mv["rows"]) >= 1
    # Shell endpoint includes live area_ops badge count
    st, sh, _ = client.req("/api/r/shell")
    assert st == 200 and "area_ops" in sh["badges"] and sh["badges"]["area_ops"] >= 0


def test_web_google_search_prompt_paste_and_review_queue(web):
    srv, eng, pid, *_ = web
    with session_scope(eng) as s:
        s.scalar(select(User).where(User.username == "admin")).web_access = True
        cat = catalog.save_category(s, None, "Rulmanlar", catalog.parse_fields("İç çap|sayı|mm\nDış çap|sayı|mm"), "RLM")
        product = s.get(Product, pid)
        product.category_id, product.name, product.brand, product.code = cat.id, "SKF rulman", "", "6204-2RS"
        category_id = cat.id
    op, adm = Client(srv), Client(srv)
    assert op.req("/api/login", {"username":"ali", "password":"parola1234"})[0] == 200
    assert adm.req("/api/login", {"username":"admin", "password":"admin12345"})[0] == 200
    inp = {"name":"SKF rulman", "code":"6204-2RS", "category_id":category_id}
    assert op.req("/api/w/ai_prompt", inp)[0] == 400
    assert adm.req("/api/w/ai_suggest")[0] == 404
    assert adm.req("/api/w/ai_batch_scan")[0] == 404
    st, question, _ = adm.req("/api/w/ai_product_question", {**inp, "field":"@material", "question":"Malzeme nedir?"})
    assert st == 200 and question["search_url"] == "https://www.google.com/ai"
    assert question["chatgpt_url"] == "https://chatgpt.com/"
    assert question["field"]["label"] == "Malzeme" and "6204-2RS" in question["prompt"]
    assert "answer" not in question
    st, request, _ = adm.req("/api/w/ai_prompt", inp)
    assert st == 200 and request["search_url"] == "https://www.google.com/ai" and "İç çap" in request["prompt"]
    assert request["chatgpt_url"] == "https://chatgpt.com/" and "Web’de arama yap." in request["prompt"]
    st, queue, _ = adm.req("/api/r/ai_batch_candidates?scope=missing_specs")
    assert st == 200 and any(product["id"] == pid for product in queue)
    raw = '{"brand":"SKF","code":"6204-2RS","specs":{"İç çap":"20 mm"}}'
    st, parsed, _ = adm.req("/api/w/ai_parse", {**inp, "raw":raw})
    inner = catalog.slug("İç çap")
    assert st == 200 and parsed["specs"][inner] == "20"
    with session_scope(eng) as s:
        pending = s.get(Product, pid)
        assert pending.brand == "" and pending.specs == {}
    changes = {"brand":parsed["brand"], "specs":parsed["specs"], "expected_category_id":category_id}
    st, applied, _ = adm.req("/api/w/ai_batch_apply", {"items":[{"id":pid, "changes":changes}]})
    assert st == 200 and applied["applied"] == 1
    with session_scope(eng) as s:
        product = s.get(Product, pid)
        assert product.brand == "SKF" and product.specs[inner] == 20
