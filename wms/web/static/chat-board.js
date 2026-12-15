"use strict";

Object.assign(L, {
  teamBoard: "Ekip panosu", boardTasks: "Görevler", boardNotes: "Notlar", boardDone: "Bitenler",
  boardNoTasks: "Açık görev yok.", boardNoNotes: "Henüz ekip notu yok.", boardNoDone: "Tamamlanan görev yok.",
  boardWriteNote: "Ekip için bir not yazın…", boardWriteTask: "Yapılacak işi yazın…", boardAdd: "Ekle",
  boardComplete: "Tamamla", boardReopen: "Yeniden aç", boardBy: "Tamamlayan",
  boardClose: "Panoyu kapat", boardNewest: "En yeni", boardOlder: "Daha eski"
});

function teamBoard(close) {
  let view = "tasks", cursor = 0, version = 0, data = null, busy = false;
  const drafts = new Map();
  const list = h("div", { class: "chat-board-entries", tabindex: "0", "aria-label": t("teamBoard") });
  const status = h("div", { role: "status" });
  const composer = h("textarea", { rows: 2, maxlength: 500 });
  const tabs = seg([["tasks", t("boardTasks")], ["notes", t("boardNotes")], ["completed", t("boardDone")]], view, value => {
    drafts.set(view, composer.value);
    view = value;
    composer.value = drafts.get(value) || "";
    data = null;
    cursor = 0;
    updateInput();
    list.replaceChildren(loadingState());
    load();
  });
  const add = btn(t("boardAdd"), "plus", "primary", async () => {
    if (add.disabled) return;
    const text = composer.value, target = view;
    await write(async () => {
      await act("team_chat_entry_add", { kind: target === "notes" ? "note" : "task", body: text });
      if (view === target && composer.value === text) composer.value = "";
      else if (drafts.get(target) === text) drafts.delete(target);
      return view === target ? 0 : cursor;
    });
  });
  const newer = btn(t("boardNewest"), "chevrons-left", "ghost", () => load(0));
  const older = btn(t("boardOlder"), "chevrons-right", "ghost", () => load(data.next));
  newer.hidden = older.hidden = true;
  const closeBtn = btn("", "x", "ghost", close, t("boardClose"));
  closeBtn.setAttribute("aria-label", t("boardClose"));
  const node = h("aside", { class: "chat-board", "aria-label": t("teamBoard") },
    h("div", { class: "bar chat-board-head" }, h("h2", { text: t("teamBoard") }), closeBtn),
    tabs, list, h("div", { class: "bar" }, newer, older), status,
    h("div", { class: "chat-board-compose" }, composer, add));
  composer.addEventListener("input", updateInput);
  updateInput();

  function updateInput() {
    const caption = t(view === "notes" ? "boardWriteNote" : "boardWriteTask");
    composer.placeholder = caption;
    composer.setAttribute("aria-label", caption);
    add.hidden = composer.hidden = view === "completed";
    add.disabled = busy || !composer.value.trim();
  }

  async function write(change) {
    if (busy) return;
    busy = true;
    updateInput();
    try { await load(await change()); }
    catch (error) { status.replaceChildren(msg("err", error.message)); }
    finally { busy = false; updateInput(); }
  }

  async function load(before = cursor) {
    if (node.hidden) return true;
    const request = ++version;
    try {
      const result = await rd("team_chat_board", { view, before });
      if (request !== version || !node.isConnected) return false;
      if (cursor === before && JSON.stringify(result) === JSON.stringify(data)) {
        status.replaceChildren();
        return true;
      }
      data = result;
      cursor = before;
      status.replaceChildren();
      newer.hidden = !cursor;
      older.hidden = !data.next;
      const cards = data.items.map(entry => {
        const done = view === "completed";
        const action = view === "notes" ? null : btn(t(done ? "boardReopen" : "boardComplete"),
          done ? "undo" : "check", "ghost", () => write(async () => {
            await act("team_chat_task_complete", { id: entry.id, done: !done });
            return cursor;
          }));
        return h("article", { class: "chat-board-entry" }, h("p", { text: entry.body }),
          h("div", { class: "chat-board-entry-footer" },
            h("small", { class: "muted", text: entry.author + " · " + dt(entry.at) }), action),
          done ? h("small", { class: "muted", text: t("boardBy") + " · " + entry.completed_by }) : null);
      });
      list.replaceChildren(...(cards.length ? cards : [h("p", {
        class: "muted", text: t({ tasks: "boardNoTasks", notes: "boardNoNotes", completed: "boardNoDone" }[view])
      })]));
      return true;
    } catch (error) {
      if (request === version && node.isConnected) status.replaceChildren(retryState(t("teamBoard"), error.message, () => load(before)));
      return false;
    }
  }

  return { node, load, focus: () => closeBtn.focus() };
}
