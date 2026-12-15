"use strict";

Object.assign(L, {
  chatPage: "Sohbet", chatGeneral: "Genel sohbet", chatNotes: "Notlar ve uyarılar", chatPeople: "Kişiler",
  chatFind: "Kişi ara…", chatNoPeople: "Eşleşen kişi yok.", chatMe: "Sen", chatPrivate: "Özel konuşma",
  chatPublicHint: "Bu sohbeti tüm ekip üyeleri görebilir.",
  chatNotesHint: "Size gönderilen notlar ve uyarılar burada görünür.",
  teamNote: "Not", teamWarning: "Uyarı", teamBody: "Mesaj", teamPlaceholder: "Mesajınızı yazın…",
  teamSend: "Gönder", teamRead: "Okundu işaretle", teamEmpty: "Henüz mesaj yok.",
  teamMore: "Önceki mesajlar", teamReply: "Yanıtla", teamReplyTitle: "Yanıtlanan mesaj",
  teamCancelReply: "Yanıtı iptal et", chatPrivateMessages: "Özel mesajlar", chatAttach: "Dosya ekle",
  chatRemoveFile: "Eki kaldır", chatSaveFile: "Eki kaydet", chatFileLimit: "Dosya 5 MB sınırını aşamaz ve boş olamaz.",
  chatInbox: "Gelen", chatLatest: "Son mesaja git", chatBack: "Sohbet listesine dön"
});

ROUTES.chat = (root, initial = "") => {
  const generalNotice = btn(t("chatGeneral"), "chat", "", () => openChannel("general"));
  const privateNotice = btn(t("chatPrivateMessages"), "bell", "", () => {
    const target = users.find(user => user.unread);
    if (target) openChannel(target.id);
  });
  privateNotice.disabled = true;
  const settings = btn("", "sliders", "ghost", () =>
    dialog(t("chatSettings"), chatSoundSetting(), [{ text: t("close"), onclick: () => {} }]), t("chatSettings"));
  generalNotice.classList.add("chat-overview-action");
  privateNotice.classList.add("chat-overview-action");
  header(root, "chat", [generalNotice, privateNotice, settings], t("chatPage")).classList.add("chat-page-head");
  root.classList.add("chat-page");
  const mobile = matchMedia("(max-width: 700px), (max-width: 900px) and (pointer: coarse)");
  const compact = matchMedia("(max-width: 1050px)");
  let boardOpen = !compact.matches;
  let channel = "general", revision = 0, rows = [], next = 0, users = [], replyTo = null;
  let sending = false, file = null;
  let counts = { general: 0, private: 0, notes: 0 };
  const drafts = new Map();
  const people = h("div", { class: "chat-people" });
  const peopleSearch = srch(t("chatFind"), drawContacts);
  peopleSearch.input.setAttribute("aria-label", t("chatFind"));
  const general = btn(t("chatGeneral"), "chat", "ghost", () => openChannel("general"));
  const notes = btn(t("chatNotes"), "bell", "ghost", () => openChannel("notes"));
  const directory = h("nav", { class: "chat-directory", "aria-label": t("chatPage") }, general, notes,
    h("strong", { text: t("chatPeople") }), peopleSearch, people);
  const title = h("h2");
  const scope = h("p", { class: "muted" });
  const back = btn("", "chevrons-left", "ghost", () => {
    if (window.history.state?.chatFromDirectory) window.history.back();
    else {
      window.history.replaceState(null, "", "#/chat");
      showDirectory();
    }
  }, t("chatBack"));
  back.classList.add("chat-back");
  const boardButton = btn(t("teamBoard"), "list", "ghost", () => {
    setBoard(!boardOpen);
    if (boardOpen && compact.matches) board.focus();
  });
  const board = teamBoard(() => { setBoard(false); boardButton.focus(); });
  const history = h("div", { class: "team-message-history", tabindex: "0", "aria-label": t("chatPage") });
  const latest = btn("", "chevrons-right", "ghost", () => {
    history.scrollTop = history.scrollHeight;
    history.focus({ preventScroll: true });
  }, t("chatLatest"));
  latest.classList.add("chat-latest");
  latest.hidden = true;
  const nearEnd = () => history.scrollHeight - history.scrollTop - history.clientHeight < 32;
  let following = true;
  const more = btn(t("teamMore"), null, "ghost", () => load(next));
  const input = h("textarea", { rows: 1, maxlength: 1500, placeholder: t("teamPlaceholder"), "aria-label": t("teamBody") });
  const filePicker = h("input", { type: "file", hidden: true });
  const attachmentLabel = h("span", { class: "chat-file-name" });
  const attachmentRow = h("div", { class: "bar chat-selected-file", hidden: true }, attachmentLabel,
    btn(t("chatRemoveFile"), "x", "ghost", () => setFile(null)));
  const addFile = btn("", "paperclip", "ghost", () => filePicker.click(), t("chatAttach"));
  const kind = sel([["chat", t("teamBody")], ["note", t("teamNote")], ["warning", t("teamWarning")]], "chat",
    { "aria-label": t("typeCol") });
  const status = h("div", { role: "status" });
  const quote = h("span");
  const replyBar = h("div", { class: "bar team-reply-context", hidden: true }, quote,
    btn(t("teamCancelReply"), "x", "ghost", clearReply));
  const send = btn("", "upload", "primary", sendMessage, t("teamSend"));
  const compose = h("div", { class: "team-message-compose" }, replyBar, filePicker, attachmentRow, kind,
    h("div", { class: "chat-compose-actions" }, addFile, input, send));
  const pane = h("section", { class: "chat-pane" }, h("header", { class: "chat-pane-head" },
    h("div", { class: "chat-title-row" }, back, h("div", { class: "chat-title" }, title, scope), boardButton)),
    h("div", { class: "chat-history-wrap" }, history, latest), status, compose);
  const layout = h("div", { class: "chat-layout", "data-chat-open": "false" }, directory, pane, board.node);
  layout.dataset.channel = channel;
  layout.openChatChannel = openChannel;
  layout.restoreChatRoute = restoreChatRoute;
  history.addEventListener("scroll", () => {
    following = nearEnd();
    latest.hidden = following;
  }, { passive: true });
  history.addEventListener("load", event => {
    if (event.target instanceof HTMLImageElement && following) history.scrollTop = history.scrollHeight;
  }, true);
  root.append(layout);
  let compactWidth = compact.matches;
  const observeLayout = new ResizeObserver(() => {
    if (!root.isConnected) {
      observeLayout.disconnect();
      return;
    }
    if (compactWidth !== compact.matches) {
      compactWidth = compact.matches;
      setBoard(!compactWidth);
    }
    if (following && history.clientHeight) history.scrollTop = history.scrollHeight;
  });
  observeLayout.observe(layout);
  observeLayout.observe(history);
  send.addEventListener("mousedown", event => {
    if (document.activeElement === input) event.preventDefault();
  });
  input.addEventListener("input", updateSend);
  filePicker.addEventListener("change", () => {
    const selected = filePicker.files[0];
    filePicker.value = "";
    if (!selected) return;
    if (!selected.size || selected.size > 5 * 1024 * 1024) { fail(t("chatFileLimit")); return; }
    setFile(selected);
  });
  input.addEventListener("keydown", event => {
    if (event.key === "Enter" && !event.shiftKey && !event.isComposing && !mobile.matches) {
      event.preventDefault();
      sendMessage();
    }
  });

  function setBoard(open) {
    boardOpen = open;
    const visible = open && channel === "general";
    boardButton.hidden = channel !== "general";
    boardButton.setAttribute("aria-expanded", String(visible));
    board.node.hidden = !visible;
    layout.dataset.boardOpen = String(visible);
    if (visible) board.load();
    else if (following) history.scrollTop = history.scrollHeight;
  }

  function showDirectory() {
    revision++;
    layout.dataset.chatOpen = "false";
    setBoard(!compact.matches);
    directory.querySelector('[aria-current="page"]')?.focus({ preventScroll: true });
    return load();
  }

  function restoreChatRoute(value) {
    if (["general", "notes", "inbox"].includes(value)) return openChannel(value, false);
    if (/^[1-9]\d*$/.test(value) && Number.isSafeInteger(Number(value))) return openChannel(Number(value), false);
    return showDirectory();
  }

  function openChannel(target, updateLocation = true) {
    const wasDirectory = layout.dataset.chatOpen === "false";
    drafts.set(channel, [input.value, kind.value, file, replyTo, quote.textContent]);
    channel = target;
    layout.dataset.channel = String(target);
    if (updateLocation) {
      const hash = "#/chat/" + encodeURIComponent(target);
      if (mobile.matches && wasDirectory && location.hash === "#/chat")
        window.history.pushState({ chatFromDirectory: true }, "", hash);
      else window.history.replaceState(window.history.state, "", hash);
    }
    const [text, type, attachment, savedReply, savedQuote] = drafts.get(target) || ["", "chat", null, null, ""];
    input.value = text;
    kind.value = type;
    setFile(attachment);
    rows = []; next = 0;
    following = true;
    latest.hidden = true;
    replyTo = savedReply;
    quote.textContent = savedQuote;
    replyBar.hidden = !savedReply;
    status.replaceChildren();
    history.replaceChildren(loadingState());
    layout.dataset.chatOpen = "true";
    if (target === "general" && compact.matches) boardOpen = false;
    setBoard(boardOpen);
    drawContacts();
    const result = load(0, true);
    if (mobile.matches) back.focus({ preventScroll: true });
    return result;
  }

  function drawContacts() {
    for (const [target, control] of [["general", general], ["notes", notes]]) {
      if (channel === target) control.setAttribute("aria-current", "page");
      else control.removeAttribute("aria-current");
    }
    const words = searchFold(peopleSearch.input.value.trim()).split(/\s+/);
    const shown = users.filter(user => words.every(word => searchFold(user.name + " " + user.username).includes(word)))
      .sort((a, b) => Number(Boolean(b.unread)) - Number(Boolean(a.unread)));
    const focused = document.activeElement?.dataset.chatPerson;
    people.replaceChildren(...shown.map(user => {
      const initials = user.name.split(/\s+/).slice(0, 2).map(word => Array.from(word)[0]).join("");
      return h("button", { type: "button", class: "chat-person", "data-chat-person": user.id,
        "aria-current": channel === user.id ? "page" : null, onclick: () => openChannel(user.id) },
      h("span", { class: "chat-avatar", "aria-hidden": "true", text: initials }),
      h("span", { text: user.name }), user.unread ? h("span", { class: "pill primary", text: user.unread }) : null);
    }));
    if (!shown.length) people.append(h("p", { class: "muted", text: t("chatNoPeople") }));
    if (focused && document.activeElement === document.body) {
      [...people.children].find(person => person.dataset.chatPerson === focused)?.focus();
    }
    title.textContent = typeof channel === "number" ? users.find(user => user.id === channel)?.name || t("chatPrivate")
      : t({ general: "chatGeneral", notes: "chatNotes", inbox: "chatInbox" }[channel]);
    scope.textContent = t(typeof channel === "number" ? "chatPrivate" : channel === "general" ? "chatPublicHint" : "chatNotesHint");
    compose.hidden = channel === "notes" || channel === "inbox";
    kind.hidden = typeof channel !== "number";
    updateSend();
    for (const [element, title, key] of [[generalNotice, "chatGeneral", "general"], [privateNotice, "chatPrivateMessages", "private"],
      [general, "chatGeneral", "general"], [notes, "chatNotes", "notes"]]) {
      const caption = t(title) + (counts[key] ? " (" + counts[key] + ")" : "");
      element.lastChild.textContent = caption;
    }
    privateNotice.disabled = !users.some(user => user.unread);
  }

  function clearReply() { replyTo = null; replyBar.hidden = true; }
  function updateSend() { send.disabled = sending || (!input.value.trim() && !file) || compose.hidden; }
  function setFile(value) {
    file = value;
    attachmentRow.hidden = !file;
    attachmentLabel.textContent = file?.name || "";
    updateSend();
  }

  function encodeFile(source) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onerror = () => reject(new Error(t("chatFileLimit")));
      reader.onload = () => resolve({ name: source.name, data: String(reader.result).split(",")[1] });
      reader.readAsDataURL(source);
    });
  }

  async function sendMessage() {
    if (send.disabled) return;
    const target = channel, body = input.value, picked = file, type = kind.value, reply = replyTo;
    sending = true;
    updateSend();
    try {
      const attachment = picked ? await encodeFile(picked) : null;
      if (target === "general") await act("team_chat_send", { body, attachment });
      else await act("user_message_send", { recipient: target, kind: type, body, reply_to: reply, attachment });
      if (channel === target) {
        if (input.value === body) input.value = "";
        if (file === picked) setFile(null);
        if (replyTo === reply) clearReply();
        await load(0, true);
      } else {
        const draft = drafts.get(target);
        if (draft?.[0] === body && draft[1] === type && draft[2] === picked && draft[3] === reply) drafts.delete(target);
      }
    } catch (error) {
      if (channel === target) status.replaceChildren(msg("err", error.message));
      else fail(error);
    } finally {
      sending = false;
      updateSend();
    }
  }

  async function load(cursor = 0, reset = false) {
    const id = ++revision, target = channel, privateChat = typeof target === "number";
    try {
      let data = await rd("user_messages", { box: privateChat ? "conversation" : target,
        before: cursor, partner: privateChat ? target : "" });
      if (id !== revision || !root.isConnected) return false;
      const unread = privateChat && !document.hidden && (!mobile.matches || layout.dataset.chatOpen === "true")
        ? data.items.filter(item => !item.mine && !item.read) : [];
      if (unread.length) {
        await act("user_conversation_read", { partner: target, through: unread[0].id });
        if (id !== revision || !root.isConnected) return false;
        data = await rd("user_messages", { box: "conversation", before: cursor, partner: target });
        if (id !== revision || !root.isConnected) return false;
      }
      if (target === "general" && !cursor && data.counts?.general && data.items.length && !document.hidden
          && (!mobile.matches || layout.dataset.chatOpen === "true") && !(compact.matches && boardOpen)) {
        await act("team_chat_read", { through: data.items[0].id });
        if (id !== revision || !root.isConnected) return false;
        data = await rd("user_messages", { box: "general" });
        if (id !== revision || !root.isConnected) return false;
      }
      if (reset || JSON.stringify(users) !== JSON.stringify(data.recipients) || JSON.stringify(counts) !== JSON.stringify(data.counts)) {
        users = data.recipients;
        counts = data.counts || counts;
        drawContacts();
      }
      const tail = rows.length > 30 && data.items.length ? rows.filter(row => row.id < data.items.at(-1).id) : [];
      const incoming = cursor ? [...rows, ...data.items] : [...data.items, ...tail];
      const older = !cursor && tail.length ? next : data.next;
      if (reset || older !== next || JSON.stringify(incoming) !== JSON.stringify(rows) || !history.childElementCount) {
        rows = incoming;
        next = older;
        drawHistory(cursor, reset);
      }
      status.replaceChildren();
      return true;
    } catch (error) {
      if (id === revision && root.isConnected) status.replaceChildren(retryState(t("chatPage"), error.message, () => load(cursor, true)));
      return false;
    }
  }

  function drawHistory(cursor, reset) {
    const top = history.scrollTop, height = history.scrollHeight;
    const atEnd = following || nearEnd();
    let day = "";
    const thread = [...rows].reverse().flatMap(message => {
      const note = message.kind === "note" || message.kind === "warning";
      const mark = ["notes", "inbox"].includes(channel) && !message.read ? btn(t("teamRead"), "check", "ghost", async () => {
        try { await act("user_message_read", { id: message.id }); load(); }
        catch (error) { fail(error); }
      }) : null;
      const reply = message.reply_from ? btn(t("teamReply"), "undo", "ghost", () => {
        if (channel !== message.reply_from) openChannel(message.reply_from);
        replyTo = message.id;
        quote.textContent = t("teamReplyTitle") + " · " + (message.body || message.attachment?.name || "").slice(0, 100);
        replyBar.hidden = false;
        input.focus();
      }) : null;
      const date = message.at.slice(0, 10), divider = date !== day;
      day = date;
      const card = h("article", { class: "team-message", "data-mine": message.mine ? "true" : null },
        h("div", { class: "bar" }, h("strong", { text: message.mine ? t("chatMe") : message.name }),
          note ? h("span", { class: message.kind === "warning" ? "pill warning" : "pill primary",
            text: t(message.kind === "warning" ? "teamWarning" : "teamNote") }) : null,
          h("time", { class: "muted", datetime: message.at, text: message.at.slice(11, 16) })),
        message.quote ? h("blockquote", { class: "team-message-quote", text: message.quote }) : null,
        message.body ? h("p", { text: message.body }) : null,
        message.attachment ? attachmentView(message.attachment) : null,
        mark || reply ? h("div", { class: "bar" }, reply, mark) : null);
      return divider ? [h("time", { class: "chat-day muted", datetime: date,
        text: new Date(date + "T12:00").toLocaleDateString(loc()) }), card] : [card];
    });
    history.replaceChildren(...(next ? [more] : []), ...(thread.length ? thread : [h("p", { class: "muted chat-empty", text: t("teamEmpty") })]));
    history.scrollTop = cursor ? top + history.scrollHeight - height : reset || atEnd ? history.scrollHeight : top;
    if (history.clientHeight) {
      following = nearEnd();
      latest.hidden = following;
    }
  }

  drawContacts();
  live(async () => (await Promise.all([load(), board.load()])).every(Boolean));
  if (initial) return restoreChatRoute(initial);
  setBoard(boardOpen);
  return load(0, true);
};

function attachmentView(file) {
  const url = "/api/chat_attachment?id=" + encodeURIComponent(file.id);
  return h("div", { class: "chat-attachment" },
    file.image ? h("a", { href: url + "&preview=1", target: "_blank", rel: "noopener", "aria-label": file.name },
      h("img", { src: url + "&preview=1", loading: "lazy", alt: file.name })) : null,
    h("a", { class: "chat-file-name", href: url, download: file.name }, ic("download"), file.name));
}
