"use strict";

Object.assign(L, {
  chatSettings: "Sohbet ayarları", chatSound: "Sohbet bildirim sesi",
  chatOpenNotice: "Sohbeti aç", chatCloseNotice: "Bildirimi kapat"
});

const CHAT_SOUND_KEY = "wms-chat-sound";
let chatSound = false, chatAudio, chatNoticeSession;
try { chatSound = localStorage.getItem(CHAT_SOUND_KEY) === "1"; } catch (_) { /* private mode */ }

function chatSoundSetting() {
  const option = chk(chatSound, t("chatSound"));
  option.input.addEventListener("change", () => {
    chatSound = option.input.checked;
    try { localStorage.setItem(CHAT_SOUND_KEY, chatSound ? "1" : "0"); } catch (_) { /* private mode */ }
    if (chatSound) prepareChatAudio();
  });
  return option;
}

function prepareChatAudio() {
  if (!chatSound) return;
  const Audio = window.AudioContext || window.webkitAudioContext;
  if (!Audio) return;
  try {
    chatAudio ||= new Audio();
    if (chatAudio.state === "suspended") chatAudio.resume().catch(() => {});
  } catch (_) { /* sound is optional */ }
}

document.addEventListener("pointerdown", prepareChatAudio, { passive: true });
document.addEventListener("keydown", prepareChatAudio);
window.addEventListener("storage", event => {
  if (event.key === CHAT_SOUND_KEY) chatSound = event.newValue === "1";
});

function playChatSound() {
  if (!chatSound || chatAudio?.state !== "running") return;
  const now = chatAudio.currentTime;
  for (const [frequency, offset] of [[620, 0], [830, 0.095]]) {
    const tone = chatAudio.createOscillator(), volume = chatAudio.createGain();
    const start = now + offset;
    tone.frequency.value = frequency;
    volume.gain.setValueAtTime(0.001, start);
    volume.gain.exponentialRampToValueAtTime(0.09, start + 0.02);
    volume.gain.exponentialRampToValueAtTime(0.001, start + 0.16);
    tone.connect(volume).connect(chatAudio.destination);
    tone.onended = () => { tone.disconnect(); volume.disconnect(); };
    tone.start(start);
    tone.stop(start + 0.17);
  }
}

function stopChatNotices() {
  if (chatNoticeSession) clearInterval(chatNoticeSession.timer);
  chatNoticeSession = null;
  $("chat-alerts").replaceChildren();
}

function startChatNotices() {
  stopChatNotices();
  const current = { owner: ME, cursor: null, pending: false };
  chatNoticeSession = current;
  pollChatNotices();
  current.timer = setInterval(pollChatNotices, 4000);
}

async function pollChatNotices() {
  const current = chatNoticeSession;
  if (!current || document.hidden || current.pending || ME !== current.owner) return;
  current.pending = true;
  try {
    const feed = await rd("chat_notifications", current.cursor || {});
    if (chatNoticeSession !== current || ME !== current.owner || !feed.cursor) return;
    current.cursor = feed.cursor;
    const view = CUR === "chat" && document.hasFocus() && document.querySelector(".chat-pane")?.getClientRects().length
      ? document.querySelector(".chat-layout")?.dataset.channel : null;
    const items = feed.items.filter(item => String(item.channel) !== view);
    if (items.length) {
      for (const item of items) showChatNotice(item);
      playChatSound();
      refreshShell();
    }
  } catch (_) { /* retry on the next poll */ }
  finally { current.pending = false; }
}

document.addEventListener("visibilitychange", pollChatNotices);

function showChatNotice(item) {
  const host = $("chat-alerts");
  for (const previous of host.children) {
    if (previous.dataset.channel === String(item.channel)) previous.remove();
  }
  const caption = item.channel === "general" ? t("chatGeneral") + " · " + item.name : item.name;
  const open = h("button", { class: "chat-alert-open", type: "button", onclick: () => {
    card.remove();
    const layout = document.querySelector("#app .chat-layout");
    if (CUR === "chat" && layout?.openChatChannel) layout.openChatChannel(item.channel);
    else go("#/chat/" + encodeURIComponent(item.channel));
  } }, ic("chat"), h("span", {}, h("strong", { text: caption + (item.count > 1 ? " (" + item.count + ")" : "") }),
    h("span", { text: item.text || t("chatAttach") })));
  const close = btn("", "x", "ghost", () => card.remove(), t("chatCloseNotice"));
  const card = h("div", { class: "chat-alert-card", "data-channel": item.channel }, open, close);
  host.append(card);
  while (host.childElementCount > 4) host.firstElementChild.remove();
  let timeout;
  const arm = () => { clearTimeout(timeout); timeout = setTimeout(() => card.remove(), 9000); };
  const pause = () => clearTimeout(timeout);
  card.addEventListener("mouseenter", pause);
  card.addEventListener("mouseleave", () => { if (!card.contains(document.activeElement)) arm(); });
  card.addEventListener("focusin", pause);
  card.addEventListener("focusout", event => { if (!card.contains(event.relatedTarget) && !card.matches(":hover")) arm(); });
  arm();
}
