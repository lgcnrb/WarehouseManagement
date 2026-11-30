"use strict";

Object.assign(L, {
  statPeriod: "İstatistik dönemi",
  statTitle: "Sistem istatistikleri",
  statSub: "API trafiği, yanıt süreleri ve bekleyen depo işleri",
  statRequests: "API isteği",
  statProblems: "Sorunlu istek",
  statAvgTime: "Ortalama süre",
  statSeen: "Gözlenen uç nokta",
  statReqUnit: "istek",
  statBadUnit: "sorunlu",
  statVolume: "İstek dağılımı",
  statDone: "Tamamlanan",
  statFailed: "Hatalı / kesilen",
  statFind: "Yol veya yöntem ara",
  statFindIn: "Uç noktalarda ara",
  statCut: "Kesilen",
  statSilent: "Kaydı olmayan",
  statFilter: "Sonuç filtresi",
  statMostBad: "En çok sorun",
  statBusiest: "En yoğun",
  statSlowAvg: "En yavaş ortalama",
  statLongest: "En uzun yanıt",
  statSort: "Sıralama",
  statNone: "Bu seçim için istek kaydı yok.",
  statEndpoint: "Uç nokta",
  statReqCol: "İstek",
  statAvg: "Ort.",
  statMax: "Maks.",
  statPending: "Şu an bekleyen işler",
  statAnalysis: "Uç nokta analizi",
  statNote: "Seçili dönemde erişim günlüğüne yazılan API istekleri. Başarılı sürüm yoklamaları kapsam dışıdır."
});

async function statisticsView(root) {
  const days = sel([[1,t("todayName")],[7,t("dateRange7")],[30,t("dateRange30")],[90,t("dateRange90")]], "1",
    {"aria-label":t("statPeriod")});
  const reload = btn(t("refreshSettings"), "refresh", "", load);
  const content = h("div",{class:"stat-content"});
  const heading = h("div",{class:"stat-heading"},h("div",{},
    h("h2",{text:t("statTitle")}),
    h("p",{text:t("statSub")})),
    h("div",{class:"bar"},days,reload));
  root.append(heading,content);
  let ticket = 0, query = "", status = "all", order = "errors";
  days.onchange = load;
  async function load() {
    const current = ++ticket;
    content.setAttribute("aria-busy","true");
    content.replaceChildren(loadingState());
    try {
      const [stats, shell] = await Promise.all([rd("endpoint_stats",{days:days.value}),rd("shell")]);
      if (current !== ticket || !root.isConnected) return;
      draw(stats,shell.todo);
    } catch (e) {
      if (current === ticket && root.isConnected) content.replaceChildren(retryState(t("pageUnavailable"),e.message,load));
    } finally {
      if (current === ticket) content.removeAttribute("aria-busy");
    }
  }
  function draw(stats,tasks) {
    const endpointRows = new Map(stats.endpoints.map(row=>[row.method+" "+row.path,row]));
    for (const [method,path] of stats.catalog) {
      const key = method+" "+path;
      if (!endpointRows.has(key)) endpointRows.set(key,{method,path,requests:0,client:0,server:0,unfinished:0,avg:null,peak:null});
    }
    const metrics = h("div",{class:"stat-kpis"});
    for (const [title,value,icon] of [
      [t("statRequests"),fmt(stats.requests),"activity"],
      [t("statProblems"),fmt(stats.errors),"alert"],
      [t("statAvgTime"),stats.avg===null?"—":fmt(stats.avg)+" ms","activity"],
      [t("statSeen"),fmt(stats.endpoints.length),"layers"]
    ]) {
      const tile=kpi(title,icon);tile.set(value);metrics.append(tile);
    }
    const graph=h("div",{class:"stat-bars"});
    const max=Math.max(1,...stats.timeline.map(row=>row.total));
    for(const row of stats.timeline){
      const text=row.label+" · "+fmt(row.total)+" "+t("statReqUnit")+" · "+fmt(row.errors)+" "+t("statBadUnit");
      const ok=h("i",{class:"stat-ok"}), error=h("i",{class:"stat-error"});
      ok.style.height=100*(row.total-row.errors)/max+"%";
      error.style.height=100*row.errors/max+"%";
      graph.append(h("div",{title:text,"aria-label":text,role:"img"},error,ok));
    }
    const flow=h("div",{class:"stat-tasks"});
    for(const task of tasks){
      flow.append(h("button",{type:"button",disabled:!task.allowed,onclick:()=>go(task.href)},tr(task.text),h("b",{text:fmt(task.n)})));
    }
    if(!tasks.length)flow.append(h("p",{text:t("noTodo")}));
    const traffic=card(t("statVolume"),stats.time+" · "+stats.zone,[],graph,
      h("div",{class:"stat-axis"},stats.timeline[0].label,h("span",{text:stats.timeline.at(-1).label})),
      h("div",{class:"stat-key"},h("span",{},t("statDone")),h("span",{},t("statFailed"))));
    const results=h("div",{class:"stat-table"});
    const search=inp("search",query,{placeholder:t("statFind"),"aria-label":t("statFindIn")});
    const filter=sel([["all",t("allItems")],["client","4xx"],["server","5xx"],["unfinished",t("statCut")],["silent",t("statSilent")]],status,{"aria-label":t("statFilter")});
    const sort=sel([["errors",t("statMostBad")],["requests",t("statBusiest")],
      ["avg",t("statSlowAvg")],["peak",t("statLongest")]],order,{"aria-label":t("statSort")});
    const problems=r=>r.client+r.server+r.unfinished;
    function rows(){
      const needle=query.trim().toLowerCase();
      const found=Array.from(endpointRows.values()).filter(r=>(status==="all"||(status==="silent"?r.requests===0:r[status]>0))&&(r.method+" "+r.path).toLowerCase().includes(needle));
      const score=r=>order==="errors"?problems(r):r[order];
      found.sort((a,b)=>score(b)-score(a)||b.requests-a.requests||a.path.localeCompare(b.path));
      if(!found.length){results.replaceChildren(h("p",{text:t("statNone")}));return;}
      const headers=[t("statEndpoint"),t("statReqCol"),"4xx","5xx",t("statCut"),t("statAvg"),t("statMax")];
      results.replaceChildren(h("table",{},h("thead",{},h("tr",{},headers.map(text=>h("th",{scope:"col",text})))),
        h("tbody",{},found.map(r=>h("tr",{},h("td",{},h("b",{text:r.method})," ",h("code",{text:r.path})),
          ...[r.requests,r.client,r.server,r.unfinished].map(n=>h("td",{text:fmt(n)})),h("td",{text:r.avg===null?"—":fmt(r.avg)+" ms"}),h("td",{text:r.peak===null?"—":fmt(r.peak)+" ms"}))))));
    }
    search.oninput=()=>{query=search.value;rows();};
    filter.onchange=()=>{status=filter.value;rows();};
    sort.onchange=()=>{order=sort.value;rows();};
    rows();
    content.replaceChildren(metrics,h("div",{class:"stat-columns"},traffic,card(t("statPending"),"",[],flow)),
      card(t("statAnalysis"),
        t("statNote"),
        [],h("div",{class:"bar"},search,filter,sort),results));
  }
  await load();
}
