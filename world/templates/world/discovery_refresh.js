// Use the same published records and list keys as the reader.
function localLabel(en, sw){ return LANG === "sw" ? sw : en; }

function discoveryLinks(ids){
  const labels = {
    writers: localLabel("Writers & Contributors", "Waandishi na wachangiaji"),
    orders: localLabel("Print orders", "Oda za nakala zilizochapishwa"),
    payments: localLabel("My payments", "Malipo yangu"),
    archive: localLabel("Through Time", "Safari ya historia")
  };
  const links = ids.filter(id => DATA.links?.[id]).map(id =>
    '<a class="btn ghost" href="' + esc(DATA.links[id]) + '">' + labels[id] + ' →</a>');
  return links.length ? '<div class="rw-tools">' + links.join("") + '</div>' : "";
}

function recommendations(){
  const seeds = [...new Set([...state.list, ...LISTS.continue().items.map(x => x.key)])]
    .map(k => byKey[k]).filter(Boolean);
  const prior = new Set(seeds.map(x => x.key));
  const attrs = ["genre","cat","author","lang","type"];
  const values = attrs.map(k => new Set(seeds.map(x=>x[k]).filter(Boolean)));
  const score = x => attrs.reduce((sum,k,i) =>
    sum + (values[i].has(x[k]) ? [8,6,4,2,1][i] : 0), 0);
  return [...B,...A,...CS,...V,...H,...R].filter(x => !prior.has(x.key))
    .map(x => ({x, weight:score(x)})).filter(e => e.weight)
    .sort((a,b) => b.weight-a.weight).map(e => e.x);
}

function bookFacts(b){
  const details = [b.genre, b.publication_year,
    b.page_count && b.page_count + localLabel(" pages"," kurasa"),
    b.reading_minutes && b.reading_minutes + localLabel(" min read"," dakika za kusoma"),
    b.isbn && "ISBN " + b.isbn].filter(Boolean);
  return details.length ? '<div class="rw-tools">' + details.map(v =>
    '<span>' + esc(v) + '</span>').join("") + '</div>' : "";
}

function exploreDate(items){
  const groups = [
    ["Tanzania", x=>x.region==="tanzania"],
    [localLabel("Elsewhere in Africa","Kwingine Afrika"), x=>["africa","east_africa"].includes(x.region)],
    [localLabel("Around the world","Kwingine duniani"), x=>!["africa","east_africa","tanzania"].includes(x.region)]
  ];
  return groups.map(([label,match]) => {
    const entries = items.filter(match);
    return entries.length ? '<section class="row"><div class="row-h"><h2>'+label+
      '</h2></div><div class="track">'+entries.map(card).join("")+'</div></section>' : "";
  }).join("");
}

function renderArtCollections(){
  if(!R.length) return renderSimple("art", R, t("art"), t("art_p"), t("empty_art"), "sqg");
  const groups = new Map([
    ["digital",localLabel("Digital Creations","Sanaa ya kidijitali")],
    ["message",localLabel("Art with a Message","Sanaa yenye ujumbe")],
    ["poetry",localLabel("Visual Poetry","Ushairi wa picha")],
    ["concept",localLabel("Illustrations & Concepts","Michoro na dhana")],
    ["museum",localLabel("Museum collection","Mkusanyiko wa makumbusho")],
    ["other",localLabel("More artwork","Sanaa nyingine")]
  ]);
  const rows = [];
  for(const [key,label] of groups){
    const entries = R.filter(x => (groups.has(x.collection) ? x.collection : "other") === key);
    if(!entries.length) continue;
    rows.push('<section class="row"><div class="row-h"><h2>' + esc(label) +
      '</h2></div><div class="grid sqg">' + entries.map(card).join("") + '</div></section>');
  }
  $("#v-art").innerHTML = '<div class="page-h"><h1>'+esc(t("art"))+'</h1></div>'+rows.join("");
}
