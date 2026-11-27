'use strict';
const I={
 map:'<path d="m3 5 6-2 6 2 6-2v16l-6 2-6-2-6 2zM9 3v16m6-14v16"/>',
 bell:'<path d="M18 8a6 6 0 0 0-12 0c0 7-3 8-3 10h18c0-2-3-3-3-10Zm-8 13h4"/>',
 calendar:'<rect x="3" y="5" width="18" height="16" rx="3"/><path d="M7 3v4m10-4v4M3 10h18"/>',
 layers:'<path d="m12 3 9 5-9 5-9-5Zm-9 9 9 5 9-5m-18 4 9 5 9-5"/>',
 filter:'<path d="M3 7h8m4 0h6M3 17h3m4 0h11"/><circle cx="13" cy="7" r="2"/><circle cx="8" cy="17" r="2"/>',
 pin:'<path d="M19 10c0 5-7 11-7 11S5 15 5 10a7 7 0 1 1 14 0Z"/><circle cx="12" cy="10" r="2"/>',
 sector:'<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M8 7V4h8v3M3 12q9 5 18 0"/>',
 down:'<path d="m8 10 4 4 4-4"/>',search:'<circle cx="10" cy="10" r="6.5"/><path d="m15 15 5 5"/>',plus:'<path d="M12 5v14M5 12h14"/>',minus:'<path d="M5 12h14"/>',
 reset:'<path d="M4 9a8 8 0 1 1 0 6m0-11v5h5"/>',arrow:'<path d="M4 12h15m-5-5 5 5-5 5"/>',
 ext:'<path d="M14 4h6v6m0-6L10 14m0-9H5v14h14v-6"/>',download:'<path d="M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4"/>',
 x:'<path d="m6 6 12 12M18 6 6 18"/>',info:'<circle cx="12" cy="12" r="9"/><path d="M12 11v6m0-10v1"/>',globe:'<circle cx="12" cy="12" r="9"/><ellipse cx="12" cy="12" rx="4" ry="9"/><path d="M3 12h18"/>',clock:'<circle cx="12" cy="12" r="9"/><path d="M12 6v6l4 2"/>',book:'<path d="M5 3h12l3 3v15H5zM8 10h9m-9 4h7"/>'
};
const icon=n=>'<svg class="ic" aria-hidden="true" viewBox="0 0 24 24">'+(I[n]||'')+'</svg>';
const esc=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const nf=n=>Number(n).toLocaleString('pl-PL',{useGrouping:'always'} );
const shortDate=s=>new Date(s+'T12:00:00Z').toLocaleDateString('pl-PL',{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'});
const month=(s,style='short')=>new Date(s+'-15T12:00:00Z').toLocaleDateString('pl-PL',{month:style,timeZone:'UTC'}).replace('.','');
const longMonth=s=>month(s,'long')+' '+s.slice(0,4);
const norm=s=>s.toLocaleLowerCase('pl').replaceAll('ł','l').normalize('NFD').replace(/[\u0300-\u036f]/g,'');
const $=s=>document.querySelector(s),app=$('#app'),dlg=$('#modal');
const sourceLink=(url,label)=>/^https:\/\//.test(url||'')?'<a class="sourcebtn" href="'+esc(url)+'" target="_blank" rel="noopener">'+esc(label)+' '+icon('ext')+'</a>':'';
const options=(list,val)=>list.map(([v,t])=>'<option value="'+esc(v)+'" '+(v===val?'selected':'')+'>'+esc(t)+'</option>').join('');
const select=(id,title,list,val,symbol)=>'<label class="selectbox">'+icon(symbol)+'<select id="'+id+'" aria-label="'+title+'">'+options(list,val)+'</select>'+icon('down')+'</label>';
const button=(action,label,cl='plain-btn',symbol='')=>'<button class="'+cl+'" data-act="'+action+'">'+(symbol?icon(symbol):'')+label+'</button>';
const keyOpen=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();e.target.dispatchEvent(new MouseEvent('click',{bubbles:true}));}};
let D=window.ETATOGRAF,regName=id=>D.geo.regions.find(r=>r.id===id)?.name||'Bez podziału terytorialnego';
const regions=()=>D.geo.regions.map(r=>[r.id,r.name]).sort((a,b)=>a[1].localeCompare(b[1],'pl'));
const state={kind:'loss',period:'3',region:'',sector:'',search:'',mode:'map',euMetric:'jobs',limit:10,sort:'date',area:'Małopolskie',year:'',country:'DE',euroMonth:'',control:'',capMetric:'control',firm:'Dino Polska',view:'mapa',zoom:1,cx:350,cy:240};
const routeNames=['mapa','raporty','europa','kapital','zrodla'];
let lastTrigger=null;
const isServer=()=>/^https?:$/.test(location.protocol);
const isLocalBackend=()=>isServer() && ['localhost','127.0.0.1','[::1]'].includes(location.hostname);
function header(k,title,highlight,desc,stamp=''){
 return '<div class="intro"><div><div class="kicker"><i class="live-dot"></i>'+k+'</div><h1>'+title+' <span class="marker">'+highlight+'</span></h1><p>'+desc+'</p></div>'+(stamp?'<div class="date-stamp">'+icon('calendar')+esc(stamp)+'</div>':'')+'</div>';
}
function initRoute(){
 let route=location.hash.slice(1).split('?')[0]||'mapa';state.view=routeNames.includes(route)?route:'mapa';resetMap();
 document.querySelectorAll('nav a').forEach(a=>a.hash==='#'+state.view?a.setAttribute('aria-current','page'):a.removeAttribute('aria-current'));
 render();window.scrollTo(0,0);
}
function resetMap(){Object.assign(state,{zoom:1,cx:350,cy:240});}
function periods(n=+state.period){
 let last=D.asOf.slice(0,7), [y,m]=last.split('-').map(Number);
 return Array.from({length:n},(_,i)=>new Date(Date.UTC(y,m-1-n+1+i,15)).toISOString().slice(0,7));
}
function eventRows(){
 const months=periods(),q=norm(state.search.trim());
 return D.events.filter(e=>e.kind===state.kind && months.includes(e.date.slice(0,7)) && (!state.region||e.region===state.region)&&(!state.sector||e.sector===state.sector)&&(!q||norm([e.name,e.city,e.region?regName(e.region):'',e.note||''].join(' ')).includes(q)))
 .sort((a,b)=>(state.sort==='count'?b.count-a.count:0)||b.date.localeCompare(a.date)||a.name.localeCompare(b.name,'pl'));
}
function tab(action,label,active){return '<button data-act="'+action+'" aria-pressed="'+active+'">'+label+'</button>';}
function render(){
 if(!D)return;
 if(state.view==='mapa')atlasPage();
 if(state.view==='raporty')reportsPage();
 if(state.view==='europa'){if(state.euMetric==='jobs')europeJobs();else europePage();}
 if(state.view==='kapital')capitalPage();
 if(state.view==='zrodla')sourcesPage();
 app.setAttribute('aria-busy','false');bindControls();bindMap();
}
function atlasPage(){
 const rows=eventRows(),loss=state.kind==='loss',months=periods(),sum=rows.reduce((a,r)=>a+r.count,0),mapped=rows.filter(e=>e.xy);
 const vals=months.map(m=>rows.filter(e=>e.date.startsWith(m)).reduce((a,r)=>a+r.count,0)),max=Math.max(1,...vals);
 const totalRegions=new Set(rows.map(e=>e.region).filter(Boolean)).size;
 const complete=months.filter(m=>m<D.asOf.slice(0,7)),latest=complete.at(-1),previous=complete.at(-2);
 const change=previous&&latest?vals[months.indexOf(latest)]-vals[months.indexOf(previous)]:null;
 const delta=change===null?'':'<div class="delta"><b>'+(change>0?'↗ +':change<0?'↘ −':'→ ')+nf(Math.abs(change))+'</b><span>'+month(latest)+' wobec '+month(previous)+' · miejsca pracy</span></div>';
 const filters=select('period','Okres',[['1','Bieżący miesiąc'],['3','Ostatnie 3 miesiące'],['6','Ostatnie 6 miesięcy']],state.period,'calendar')+
 select('region','Województwo',[['','Cała Polska'],...regions()],state.region,'pin')+
 select('sector','Branża',[['','Wszystkie branże'],...[...new Set(D.events.map(e=>e.sector))].sort().map(s=>[s,s])],state.sector,'sector');
 const search='<label class="search">'+icon('search')+'<input id="search" aria-label="Szukaj firmy lub miasta" placeholder="Firma lub miejscowość" value="'+esc(state.search)+'"></label>';
 app.innerHTML=header('Obserwatorium rynku pracy','Rynek pracy','na mapie.','Sprawdź, gdzie firmy zapowiadają zwolnienia i gdzie powstają nowe miejsca pracy.','Stan rejestru · '+shortDate(D.asOf))+
 '<div class="filterbar"><span class="fhead">'+icon('filter')+'<span>Filtry</span></span>'+filters+(state.region||state.sector||state.search?button('clear','Wyczyść','quiet'):'')+search+'</div><div class="grid"><section class="panel mapcard"><div class="panel-head"><h2>'+icon('map')+'Mapa zdarzeń</h2><div class="tabs">'+tab('loss','Zwolnienia',loss)+tab('gain','Nowe miejsca',!loss)+'</div></div>'+
 polishMap(rows,loss?'#8a143b':'#386549')+'<div class="legend"><div><b>Liczba miejsc pracy</b>'+(state.mode==='regions'?'<span class="subtle">Progi koloru: 1 · 150 · 300 · 600 · 1 000 etatów. Szary = brak wpisu.</span>':[10,18,25].map((s,i)=>'<span class="legitem"><i class="dot" style="width:'+s+'px;height:'+s+'px;background:'+(loss?'#943758':'#487950')+'"></i>'+['100','300','600'][i]+'</span>').join(''))+'</div><span>Granice PRG · Natural Earth</span></div></section>'+
 '<aside class="panel stats"><div class="stat-top"><span class="cap">W wybranym okresie</span><button data-act="method" aria-label="Jak liczymy zapowiedzi">'+icon('info')+'</button></div><div class="stat-num">'+nf(sum)+'</div><div class="metric-desc">'+(loss?'miejsc objętych redukcją':'planowanych miejsc pracy')+'</div>'+delta+'<div class="pair"><div><strong>'+rows.length+'</strong><span>'+ (rows.length===1?'zdarzenie':'zdarzeń w rejestrze')+'</span></div><div><strong>'+totalRegions+'</strong><span>woj. z lokalizacją</span></div></div><div class="trend"><h3>Zapowiedzi w czasie</h3><div class="chart">'+months.map((m,i)=>'<div class="barcol" title="'+longMonth(m)+' · '+nf(vals[i])+'"><b>'+nf(vals[i])+'</b><i style="height:'+Math.max(2,vals[i]/max*61)+'%;'+(!loss?'background:#719279':'')+'"></i><small>'+month(m)+'</small></div>').join('')+'</div><p class="note">Według miesiąca ogłoszenia. '+(D.asOf.slice(-2)!=='31'?'Ostatni miesiąc do '+shortDate(D.asOf).split(' ').slice(0,2).join(' ')+'.':'')+'</p></div></aside></div>'+
 '<div class="section-title"><div><h2>Rejestr zdarzeń <span class="filter-count">'+rows.length+'</span></h2><p>Każdy wpis prowadzi do komunikatu źródłowego.</p></div>'+button('csv','Eksport CSV','plain-btn','download')+'</div>'+
 '<section class="panel"><div class="tablewrap"><table><thead><tr><th>Firma</th><th>Miejscowość</th><th>Charakter zmiany</th><th><button data-act="sort-count">Miejsca pracy '+(state.sort==='count'?'↓':'↕')+'</button></th><th><button data-act="sort-date">Ogłoszenie '+(state.sort==='date'?'↓':'↕')+'</button></th><th></th></tr></thead><tbody>'+
 rows.slice(0,state.limit).map(e=>'<tr><td><button class="row-btn" data-event="'+esc(e.id)+'">'+esc(e.name)+'</button></td><td>'+esc(e.city)+'</td><td><span class="pill">'+esc(e.type)+'</span></td><td class="num '+(loss?'neg':'pos')+'">'+(loss?'−':'+')+nf(e.count)+(e.max?'–'+nf(e.max):'')+'</td><td>'+shortDate(e.date)+'</td><td><button data-event="'+esc(e.id)+'" aria-label="Szczegóły wpisu '+esc(e.name)+'">'+icon('arrow')+'</button></td></tr>').join('')+'</tbody></table></div>'+
 (!rows.length?'<div class="empty">Brak wpisów dla wybranych filtrów. '+button('clear','Wyczyść filtry','quiet')+'</div>':'')+'<div class="tablefoot"><span>Na mapie '+mapped.length+' z '+rows.length+' wpisów · pozostałe bez pojedynczej lokalizacji</span>'+(rows.length>state.limit?button('more','Pokaż więcej','plain-btn'):'')+'</div></section>';
}
function xy(lon,lat){return [350+(lon-19.15)*46,243+(52-lat)*75];}
const placesLabel=[[14.55,53.43,'Szczecin'],[18.64,54.35,'Gdańsk'],[23.16,53.13,'Białystok'],[21.01,52.23,'Warszawa'],[19.46,51.76,'Łódź'],[16.93,52.40,'Poznań'],[17.03,51.11,'Wrocław'],[19.94,50.06,'Kraków'],[22.57,51.25,'Lublin'],[15.51,51.94,'Zielona Góra'],[18.01,53.12,'Bydgoszcz']];
function countryLabel(lon,lat,label,cls='foreign'){const [x,y]=xy(lon,lat);return '<text x="'+x+'" y="'+y+'" text-anchor="middle" class="'+cls+'">'+label+'</text>';}
function mapShell(svg,hint){return '<div class="mapbox"><svg class="atlas" viewBox="50 0 600 480" role="group" aria-label="Interaktywna mapa">'+svg+'</svg><div class="zoom"><button data-act="plus" aria-label="Przybliż mapę">'+icon('plus')+'</button><button data-act="minus" aria-label="Oddal mapę">'+icon('minus')+'</button><button data-act="extent" aria-label="Pokaż cały obszar">'+icon('reset')+'</button></div><div class="compass">N<svg viewBox="0 0 14 23"><path d="m7 1 5 17-5-4-5 4z" fill="#50604b"/><path d="m7 1 5 17-5-4z" fill="#c5ccbf"/></svg></div><span class="map-hint">'+hint+'</span><div class="geo-tip" hidden></div></div>';}
function polishMap(rows,color,capital=false){
 const defs='<defs><pattern id="water" width="7" height="7" patternUnits="userSpaceOnUse"><rect width="7" height="7" fill="#dfebea"/><circle cx="2" cy="2" r=".5" fill="#b9cfd0"/></pattern></defs><rect x="-1000" y="-1000" width="3000" height="3000" fill="url(#water)"/>';
 const land=D.geo.land.map(a=>'<path class="country" d="'+a.d+'"/>').join('');
 const totals={};for(const r of rows){if(r.region)totals[r.region]=(totals[r.region]||0)+(r.count||0);}
 const thematic=!capital&&state.mode==='regions';
 const scale=(v)=>!v?'#e6e9df':(color==='#8a143b'?['#ead3da','#d4a7b5','#bb7a92','#954663','#742442']:['#d9e3d0','#b4c8a7','#8bab80','#61875d','#3b6641'])[[150,300,600,1000].filter(n=>v>=n).length];
 const areas=D.geo.regions.map(a=>'<path class="region" '+(capital?'':'role="button" tabindex="0" aria-label="'+esc(a.name)+'" data-region="'+a.id+'"')+' data-tip="'+esc(a.name)+(capital?'':totals[a.id]?' · '+nf(totals[a.id])+' miejsc':' · brak wpisów')+'" d="'+a.d+'" fill="'+(thematic?scale(totals[a.id]):!capital&&state.region===a.id?'#d8dec4':'#f0f1e7')+'"/>').join('');
 const labels=placesLabel.map(([lon,lat,name])=>{const [x,y]=xy(lon,lat);return '<g pointer-events="none"><circle cx="'+x+'" cy="'+y+'" r="1.6" fill="#7a8472"/><text x="'+(x+4)+'" y="'+(y-4)+'" class="city">'+name+'</text></g>';}).join('');
 let groups={};for(const r of rows.filter(e=>e.xy)){const k=r.xy.join(',');(groups[k]??=[]).push(r);}
 const mapped=rows.filter(r=>r.xy).slice().sort((a,b)=>(b.date||'').localeCompare(a.date||''));
 const newest=mapped[0],second=mapped.filter(r=>newest&&Math.hypot(r.xy[0]-newest.xy[0],r.xy[1]-newest.xy[1])>105).sort((a,b)=>b.count-a.count)[0];
 const callouts=capital?[]:[newest,second].filter(Boolean);
 const pins=Object.values(groups).map(items=>{
  const [x,y]=items[0].xy,amount=items.reduce((a,r)=>a+(r.count||1),0),r=capital?7:Math.max(4,Math.sqrt(amount)*.51);
  const key=capital?'data-firm="'+esc(items[0].name)+'"':'data-pins="'+esc(items.map(e=>e.id).join(','))+'"';
  const c=capital?(state.capMetric==='flow'?flowColor(items[0].flow):controlColor(items[0].control)):color;
  const label=capital?items[0].name:items[0].city+' · '+nf(amount)+' miejsc';
  return '<g class="pin" tabindex="0" role="button" aria-label="'+esc(label)+'" '+key+' data-tip="'+esc(label)+'" transform="translate('+x+' '+y+')"><circle r="'+(r+3)+'" fill="'+c+'" opacity=".16"/><circle r="'+r+'" fill="'+c+'" stroke="#fffefa" stroke-width="1.5"/><circle r="2" fill="#fffefa" opacity=".9"/><circle r="'+Math.max(r+3,10)+'" fill="transparent"/></g>';
 }).join('');
 const foreign=countryLabel(13.82,52.15,'NIEMCY')+countryLabel(16.3,49.55,'CZECHY')+countryLabel(19.47,48.65,'SŁOWACJA')+countryLabel(25.1,50.23,'UKRAINA')+countryLabel(24.85,52.88,'BIAŁORUŚ')+countryLabel(23.82,54.6,'LITWA')+countryLabel(20.85,54.74,'ROSJA')+countryLabel(16.6,54.99,'Morze Bałtyckie','sea');
 const toggle=capital?'':'<div class="layer-toggle tabs">'+tab('points','Punkty',!thematic)+tab('regions','Regiony',thematic)+'</div>';
 const annotation=thematic?'':callouts.map(e=>{const [x,y]=e.xy;const title=(e.name.length>18?e.name.slice(0,16)+'…':e.name)+' · '+nf(e.count),w=title.length*5.5+12;
  const left=x>405?x-w-9:x+10,top=y-25;return '<g class="map-label" data-event="'+esc(e.id)+'" data-tip="'+esc(e.city)+'"><path d="M'+x+' '+(y-4)+'l'+(x>405?-10:10)+' -9" stroke="#839079" fill="none"/><rect class="label-tag" x="'+left+'" y="'+top+'" rx="4.5" width="'+w+'" height="17"/><text class="label-ink" x="'+(left+6)+'" y="'+(top+11.5)+'">'+esc(title)+'</text></g>';}).join('');
 return mapShell(defs+land+areas+'<path class="county" d="'+D.geo.counties+'"/>'+foreign+labels+(thematic?'':pins)+annotation,capital?'Punkt wskazuje siedzibę lub zakład':'Kliknij punkt lub województwo').replace('<div class="compass">',toggle+'<div class="compass">');
}
function showDialog(html){if(!dlg.open)lastTrigger=document.activeElement;$('#dialogBody').innerHTML=html;if(!dlg.open)dlg.showModal();$('#dismiss').focus();}
function showEvent(id){const e=D.events.find(r=>r.id===id);if(!e)return;const loss=e.kind==='loss';showDialog('<div class="kicker">Karta zdarzenia · ERM</div><h2>'+esc(e.name)+'</h2><div class="detail-num '+(loss?'neg':'pos')+'">'+(e.id==='204566'?'do ':(loss?'−':'+'))+nf(e.count)+(e.max?'–'+nf(e.max):'')+'</div><div>'+(loss?'miejsc objętych zapowiedzią redukcji':'planowanych nowych miejsc pracy')+'</div><div class="detail-grid"><div><small>Ogłoszenie</small>'+shortDate(e.date)+'</div><div><small>Lokalizacja</small>'+esc(e.city)+'</div><div><small>Branża</small>'+esc(e.sector)+'</div><div><small>Zmiana</small>'+esc(e.type)+'</div></div>'+(e.note?'<p>'+esc(e.note)+'</p>':'')+((window.ETATOGRAF_LINKS||{})[e.id]?'<p><a class="sourcebtn" href="'+(location.protocol==='file:'?'https://etatograf.pl':'')+esc(window.ETATOGRAF_LINKS[e.id])+'">Szczegóły i aktualizacje zdarzenia '+icon('arrow')+'</a></p>':'')+sourceLink(e.url,'Karta Eurofound')+(e.second?'<p>'+sourceLink(e.second,'Dodatkowe źródło')+'</p>':''));}
function reportsPage(){
 const rows=D.official.filter(r=>r.area===state.area),years=[...new Set(rows.map(r=>r.period.slice(0,4)))].sort().reverse();if(!years.includes(state.year))state.year=years[0];const series={};for(const r of rows.filter(r=>r.period.startsWith(state.year))){(series[r.period]??={})[r.kind]=r;}
 const months=Object.keys(series).sort(),max=Math.max(1,...Object.values(series).flatMap(o=>Object.values(o).map(r=>r.people)));
 const latest=months.at(-1),data=series[latest]||{};
 app.innerHTML=header('Sprawozdawczość publiczna','Raporty','urzędów.','Porównaj liczbę osób zgłoszonych do zwolnienia z liczbą faktycznie zwolnionych.')+
 '<div class="filterbar">'+select('area','Obszar raportowania',[...new Set(D.official.map(r=>r.area))].map(v=>[v,v]),state.area,'pin')+select('year','Rok',years.map(v=>[v,v]),state.year,'calendar')+'</div><div class="grid"><section class="panel"><div class="panel-head"><h2>Plany i wykonanie</h2><span class="subtle">osoby / miesiąc</span></div><div class="official"><div class="offchart">'+months.map(m=>'<div class="offmonth"><div>'+['plan','done'].map(k=>series[m][k]?'<i title="'+esc(longMonth(m))+' · '+(k==='plan'?'zgłoszone':'dokonane')+' · '+nf(series[m][k].people)+'" style="height:'+Math.max(1,series[m][k].people/max*100)+'%"></i>':'').join('')+'</div><span>'+month(m)+'</span></div>').join('')+'</div><div class="legend"><div><span class="legitem"><i class="diagramKey" style="background:#cea9b2"></i>Zgłoszone</span><span class="legitem"><i class="diagramKey" style="background:var(--wine)"></i>Dokonane</span></div></div></div></section><aside class="panel stats other"><span class="cap">'+esc(longMonth(latest))+' · '+esc(state.area)+'</span><div class="stat-num">'+nf(data.done?.people??0)+'</div><div class="metric-desc">osób faktycznie zwolnionych</div><div class="pair"><div><strong>'+nf(data.plan?.people??0)+'</strong><span>osób w zgłoszeniach</span></div><div><strong>'+nf(data.done?.firms??0)+'</strong><span>zakładów zwalniających</span></div></div>'+sourceLink(data.done?.source,'Publikacja urzędu')+'</aside></div><div class="section-title"><div><h2>Dane miesięczne</h2><p>Jedno zgłoszenie może być realizowane przez kilka miesięcy.</p></div>'+button('csv','Eksport CSV','plain-btn','download')+'</div><section class="panel tablewrap"><table><thead><tr><th>Miesiąc</th><th>Osoby w zgłoszeniach</th><th>Osoby zwolnione</th><th>Zakłady zwalniające</th><th>Źródło</th></tr></thead><tbody>'+months.reverse().map(m=>'<tr><td>'+longMonth(m)+'</td><td>'+nf(series[m].plan?.people??0)+'</td><td class="num">'+nf(series[m].done?.people??0)+'</td><td>'+nf(series[m].done?.firms??0)+'</td><td>'+sourceLink(series[m].done?.source,'Dokument')+'</td></tr>').join('')+'</tbody></table></section><p class="note">Terytorium wskazuje urząd przyjmujący zawiadomienie. Zgłoszenie może obejmować osoby pracujące poza tym obszarem. Zgłoszenia i wykonanie dotyczą różnych grup pracowników.</p>';
}
const names=new Intl.DisplayNames('pl',{type:'region'});const country=c=>c==='EU27_2020'?'Unia Europejska':names.of(c==='EL'?'GR':c);
const pct=n=>typeof n==='number'?n.toLocaleString('pl-PL',{minimumFractionDigits:1})+'%':'brak danych';
function euTabs(){return '<div class="tabs">'+tab('eu-jobs','Zapowiedzi firm',state.euMetric==='jobs')+tab('eu-rate','Stopa bezrobocia',state.euMetric==='rate')+'</div>';}
function europeJobs(){
 const data=D.ermEU,pl=data.PL,c=data[state.country]||data.DE;
 const keys=Object.keys(data).sort((a,b)=>country(a).localeCompare(country(b),'pl'));
 const colors=['#e9eae1','#ead1d8','#cfa0af','#ac6c83','#8a3d5b','#68223f'];
 const layers=D.geo.europe.map(a=>{
  const row=data[a.code],level=row?[1,250,750,1500,3000].filter(v=>row.loss>=v).length:0;
  return '<path class="map-country" '+(row?'data-country="'+a.code+'" tabindex="0" role="button" aria-label="'+esc(country(a.code))+'" data-tip="'+esc(country(a.code))+' · '+nf(row.loss)+' miejsc"':'')+' d="'+a.d+'" fill="'+(a.code==='PL'?'#ffe244':row?colors[level]:'#d7dfd3')+'" style="'+(a.code===state.country?'stroke:#512538;stroke-width:2;':'')+'"/>';
 }).join('');
 app.innerHTML=header('Porównania międzynarodowe','Polska i','Europa.','Porównaj zapowiedziane redukcje i nowe miejsca pracy w krajach Unii Europejskiej.','Październik 2026')+
 '<div class="filterbar">'+euTabs()+select('country','Kraj porównania',keys.filter(k=>k!=='PL').map(k=>[k,country(k)]),state.country,'globe')+'</div><div class="grid"><section class="panel mapcard"><div class="panel-head"><h2>'+icon('globe')+'Zapowiedziane redukcje</h2><span class="subtle">październik 2026</span></div>'+mapShell('<rect x="-2000" y="-2000" width="5000" height="5000" fill="#e5edeb"/>'+layers,'Wybierz kraj do porównania')+'<div class="legend"><div>'+colors.map((v,i)=>'<span class="legitem"><i class="diagramKey" style="background:'+v+'"></i>'+['0','1–249','250–749','750–1 499','1 500–2 999','≥3 000'][i]+'</span>').join('')+'</div><span>Polska na żółto</span></div></section><aside class="panel stats other"><span class="cap">Polska · październik 2026</span><div class="stat-num">'+nf(pl.loss)+'</div><div class="metric-desc">miejsc objętych zapowiedzią redukcji</div><div class="pair"><div><strong>+'+nf(pl.gain)+'</strong><span>planowanych nowych miejsc</span></div><div><strong>'+pl.n+'</strong><span>zdarzeń ERM</span></div></div><div class="infobox"><h3>'+esc(country(state.country))+'</h3><div class="record-grid" style="margin-top:10px"><span>Zapowiedziane redukcje</span><b class="neg">'+nf(c.loss)+'</b><span>Planowane nowe miejsca</span><b class="pos">'+nf(c.gain)+'</b></div></div></aside></div><div class="section-title"><div><h2>Zmiany zatrudnienia w UE</h2><p>Duże restrukturyzacje ujęte w ERM. Liczby bezwzględne zależą też od wielkości rynku i pokrycia źródeł.</p></div>'+button('csv','Eksport CSV','plain-btn','download')+'</div><section class="panel tablewrap"><table><thead><tr><th>Kraj</th><th>Planowane redukcje</th><th>Nowe miejsca</th><th>Zdarzenia</th><th>Źródło</th></tr></thead><tbody>'+keys.sort((a,b)=>data[b].loss-data[a].loss).map(k=>'<tr><td><button data-country="'+k+'">'+esc(country(k))+'</button></td><td class="num neg">'+nf(data[k].loss)+'</td><td>'+nf(data[k].gain)+'</td><td>'+data[k].n+'</td><td>'+sourceLink(data[k].url,'Rejestr ERM')+'</td></tr>').join('')+'</tbody></table></section><p class="note">Zestawienie za zamknięty miesiąc według daty ogłoszenia i liczb publikowanych przez ERM. Zero oznacza brak wykazanej zmiany w tym rejestrze.</p>';
}
function europePage(){
 const periods=Object.keys(D.euro.PL).sort().reverse();if(!periods.includes(state.euroMonth))state.euroMonth=periods[0];
 const m=state.euroMonth,pl=D.euro.PL[m],other=D.euro[state.country]?.[m],eu=D.euro.EU27_2020?.[m];
 const keys=Object.keys(D.euro).filter(c=>c!=='EU27_2020'&&c!=='PL').sort((a,b)=>country(a).localeCompare(country(b),'pl'));
 const cols=['#dee4ce','#b8c7a2','#90a77c','#68875e','#466d4a','#27513c'];
 const countries=D.geo.europe.map(a=>{let val=D.euro[a.code]?.[m],color=typeof val==='number'?cols[[3,4,5,6,8].filter(x=>val>=x).length]:'#e4e7de';return '<path class="map-country" '+(typeof val==='number'?'data-country="'+a.code+'" tabindex="0" role="button" aria-label="'+esc(country(a.code))+' '+pct(val)+'" data-tip="'+esc(country(a.code))+' · '+pct(val)+'"':'')+' d="'+a.d+'" fill="'+(a.code==='PL'?'#ffe244':color)+'" style="'+(a.code===state.country?'stroke:#263e2b;stroke-width:2;':'')+'"/>';}).join('');
 app.innerHTML=header('Porównania międzynarodowe','Polska i','Europa.','Porównaj sezonowo wyrównaną stopę bezrobocia według jednej definicji Eurostatu.')+
 '<div class="filterbar">'+euTabs()+select('euroMonth','Miesiąc',periods.map(m=>[m,longMonth(m)]),m,'calendar')+select('country','Kraj porównania',[['EU27_2020','Unia Europejska'],...keys.map(c=>[c,country(c)])],state.country,'globe')+'</div><div class="grid"><section class="panel mapcard"><div class="panel-head"><h2>'+icon('globe')+'Stopa bezrobocia</h2><span class="subtle">15–74 lata</span></div>'+mapShell('<rect x="-1000" y="-1000" width="3000" height="3000" fill="#e5edeb"/>'+countries,'Wybierz kraj na mapie')+'<div class="legend"><div>'+cols.map((c,i)=>'<span class="legitem"><i class="diagramKey" style="background:'+c+'"></i>'+['<3%','3–4%','4–5%','5–6%','6–8%','≥8%'][i]+'</span>').join('')+'</div><span>Polska na żółto</span></div></section><aside class="panel stats other"><span class="cap">Polska · '+esc(longMonth(m))+'</span><div class="stat-num">'+pct(pl)+'</div><div class="metric-desc">aktywnych zawodowo bez pracy</div><hr class="small-sep"><div class="record-grid"><span>'+esc(country(state.country))+'</span><b>'+pct(other)+'</b><span>Średnia UE</span><b>'+pct(eu)+'</b></div><div class="big-diff">'+(typeof other==='number'?((pl-other)>0?'+':'')+(pl-other).toLocaleString('pl-PL',{minimumFractionDigits:1,maximumFractionDigits:1})+' pp.':'—')+'</div><div class="note">Różnica między Polską a wybranym obszarem.</div></aside></div><div class="section-title"><div><h2>Kraje Unii Europejskiej</h2><p>Odsetek bezrobotnych wśród aktywnych zawodowo.</p></div>'+button('csv','Eksport CSV','plain-btn','download')+'</div><section class="panel tablewrap"><table><thead><tr><th>Kraj</th><th>Stopa bezrobocia</th><th>Różnica wobec Polski</th></tr></thead><tbody>'+['PL',...keys].sort((a,b)=>(D.euro[a][m]??100)-(D.euro[b][m]??100)).map(c=>'<tr class="'+(c===state.country?'active ':'')+'country-row"><td><button data-country="'+c+'">'+esc(country(c))+'</button></td><td class="num">'+pct(D.euro[c][m])+'</td><td>'+(D.euro[c][m]==null?'—':(D.euro[c][m]-pl).toLocaleString('pl-PL',{maximumFractionDigits:1})+' pp.')+'</td></tr>').join('')+'</tbody></table></section><p class="note">'+sourceLink('https://ec.europa.eu/eurostat/databrowser/view/une_rt_m/default/table','Eurostat · une_rt_m')+'</p>';
}
function controlColor(v){return {'Polska':'#446b45','Zagranica':'#8a3450','Rozproszony':'#8a7955'}[v]||'#888';}
function flowColor(v){return v==='Dywidenda'?'#a45c35':v==='Kapitał zapasowy'?'#366a49':'#93988b';}
function capitalPage(){
 const firms=D.capital.filter(f=>!state.control||f.control===state.control).map(f=>({...f,...D.places[f.place]}));let f=firms.find(a=>a.name===state.firm)||firms[0];state.firm=f.name;
 app.innerHTML=header('Własność i podział zysku','Kapitał','firm.','Sprawdź, kto kontroluje spółkę i co jej sprawozdania mówią o podziale zysku.')+
 '<div class="filterbar"><div class="tabs">'+tab('capital-control','Własność',state.capMetric==='control')+tab('capital-flow','Podział zysku',state.capMetric==='flow')+'</div>'+select('control','Rodzaj kontroli',[['','Każdy rodzaj kontroli'],['Polska','Kontrola polska'],['Zagranica','Kontrola zagraniczna'],['Rozproszony','Akcjonariat rozproszony']],state.control,'layers')+select('firm','Wybierz spółkę',firms.map(f=>[f.name,f.name]),f.name,'sector')+'</div><div class="grid"><section class="panel mapcard"><div class="panel-head"><h2>'+icon('map')+(state.capMetric==='flow'?'Mapa podziału zysku':'Mapa własności')+'</h2><span class="subtle">'+firms.length+' opisanych firm</span></div>'+polishMap(firms,'',true)+'<div class="legend"><div>'+(state.capMetric==='flow'?['Kapitał zapasowy','Dywidenda','Brak danych'].map(v=>'<span class="legitem"><i class="dot" style="background:'+flowColor(v)+'"></i>'+v+'</span>').join(''):['Polska','Zagranica','Rozproszony'].map((v,i)=>'<span class="legitem"><i class="dot" style="background:'+controlColor(v)+'"></i>'+['Kontrola polska','Zagraniczna','Rozproszona'][i]+'</span>').join(''))+'</div><span>Granice PRG</span></div></section><aside class="panel stats other"><span class="cap">Karta firmy</span><h2 style="margin:12px 0">'+esc(f.name)+'</h2><span class="subtle">'+esc(f.point)+' · '+esc(f.city)+'</span><hr class="small-sep"><h3>'+esc(f.owner)+'</h3><p>'+esc(f.evidence)+'</p>'+sourceLink(f.source,'Źródło własności')+'<div class="infobox"><span class="cap">Podział zysku</span><h3 style="margin-top:8px">'+(f.profit?esc(f.profit):'Brak zweryfikowanej uchwały')+'</h3>'+(f.profit?'<p>'+esc(f.profitInfo)+'</p>'+sourceLink(f.report,'Uchwała za '+f.year):'<p class="note">Kraj właściciela nie przesądza, gdzie trafia zysk.</p>')+'</div></aside></div><div class="section-title"><div><h2>Spółki w rejestrze</h2><p>Wybierz firmę, aby zobaczyć dowody dotyczące jej właściciela i wyniku finansowego.</p></div></div><section class="panel tablewrap"><table><thead><tr><th>Firma</th><th>Obszar kontroli</th><th>Właściciel lub akcjonariat</th><th>Lokalizacja</th></tr></thead><tbody>'+firms.map(a=>'<tr><td><button class="row-btn" data-firm="'+esc(a.name)+'">'+esc(a.name)+'</button></td><td>'+esc(a.control)+'</td><td>'+esc(a.owner)+'</td><td>'+esc(a.city)+'</td></tr>').join('')+'</tbody></table></section>';
}
function sourcesPage(){
 const s=D.sources||[];
 app.innerHTML=header('Warsztat danych','Źródła i','metodologia.','Zakres rejestru, definicje wskaźników i historia sprawdzania publikacji.')+
 '<div class="method"><article class="panel"><h2>Zapowiedzi pracodawców</h2><p>Rejestr obejmuje wybrane publiczne zapowiedzi od czerwca 2026 r. Identyfikujemy firmę, datę ogłoszenia i charakter zmiany. Liczby z przedziałów sumujemy według dolnej granicy. Sformułowanie „do” oznacza limit planu.</p>'+sourceLink('https://apps.eurofound.europa.eu/restructuring-events','European Restructuring Monitor')+'</article><article class="panel"><h2>Zwolnienia dokonane</h2><p>W raportach urzędów pokazujemy osobno nowe zgłoszenia i wykonanie za miesiąc. Obowiązek zawiadomienia dotyczy właściwego powiatowego urzędu pracy. Zakres publikowanych materiałów zależy od urzędu.</p>'+sourceLink('https://isap.sejm.gov.pl/isap.nsf/download.xsp/WDU20240000061/O/D20240061.pdf','Ustawa o zwolnieniach grupowych')+'</article><article class="panel"><h2>Jak czytać mapę</h2><p>Punkty wskazują miejscowość zakładu. Pole koła odpowiada liczbie miejsc pracy. Wybór województwa zawęża rejestr do wpisów z przypisanym regionem. Wielozakładowe plany bez podziału pozostają w ogólnopolskiej sumie. Obszar bez wpisu oznacza brak obserwacji w rejestrze.</p>'+sourceLink('https://www.geoportal.gov.pl/pl/dane/panstwowy-rejestr-granic-prg/','Granice administracyjne · PRG')+'</article><article class="panel"><h2>Własność i przepływy</h2><p>Źródłem dla kontroli są ujawnienia akcjonariatu i dokumenty grupy. Przeznaczenie zysku potwierdzamy uchwałą konkretnej spółki za dany rok. Ustalenie, gdzie ostatecznie pozostaje marża, wymaga również danych o przepływach i odbiorcach płatności.</p></article></div>'+
 '<div class="section-title"><div><h2>Monitoring publikacji</h2><p>Codzienne sprawdzenie o 06:00 czasu polskiego przy uruchomionym serwerze oraz uzupełnienie po jego starcie.</p></div></div><section class="panel tablewrap"><table><thead><tr><th>Źródło</th><th>Dane</th><th>Ostatnia próba</th><th>Stan</th></tr></thead><tbody>'+s.map(a=>'<tr><td>'+sourceLink(a.url,a.name)+'</td><td>'+esc(a.scope)+'</td><td>'+esc(a.at?new Date(a.at).toLocaleString('pl-PL',{timeZone:'Europe/Warsaw'}):'—')+'</td><td>'+esc(a.status||'Oczekuje na połączenie')+'</td></tr>').join('')+'</tbody></table></section>'+
 '<div class="section-title"><div><h2>Materiały urzędowe</h2><p>Wykryte publikacje można śledzić przed weryfikacją liczby etatów.</p></div></div><section class="panel tablewrap"><table><thead><tr><th>Instytucja</th><th>Publikacja</th><th>Okres lub data</th></tr></thead><tbody>'+(D.notices||[]).slice(0,50).map(n=>'<tr><td>'+esc(n.publisher)+'</td><td>'+sourceLink(n.url,n.title)+'</td><td>'+esc(n.date||'—')+'</td></tr>').join('')+'</tbody></table></section>';
}
function showAlerts(){
 const online=isServer()&&D.backend;
 showDialog('<div class="modal-ico">'+icon('bell')+'</div><h2>Alerty o zwolnieniach</h2><p>Otrzymuj nowe wpisy o redukcjach i komunikaty urzędowe z wybranego obszaru w jednej wiadomości dziennie.</p><form id="subscribe"><label class="form-row">Adres e-mail<input type="email" name="email" required maxlength="254" autocomplete="email" placeholder="twoj@adres.pl"></label><label class="form-row">Obszar<select name="region">'+options([['','Cała Polska'],...regions()],state.region)+'</select></label><label style="display:flex;gap:8px;margin:16px 0;font-size:12px"><input required type="checkbox" name="consent">Chcę otrzymywać e-maile o zmianach na rynku pracy. Mogę wypisać się z każdego alertu.</label><button class="yellow-btn full" '+(!online?'disabled':'')+'>Zapisz mnie na alerty '+icon('arrow')+'</button><p class="form-msg" role="status">'+(!online?'Formularz działa po uruchomieniu lokalnego serwera.':!D.mail?'Adres zostanie zapisany lokalnie. Wysyłka oczekuje na podłączenie poczty SMTP.':'Po zapisie wyślemy link do potwierdzenia adresu.')+'</p></form>');
 $('#subscribe').onsubmit=async e=>{
  e.preventDefault();const form=e.target,b=form.querySelector('button'),msg=form.querySelector('.form-msg');b.disabled=true;
  try{const payload=Object.fromEntries(new FormData(form));const r=await fetch('/api/subscriptions',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});const j=await r.json();if(!r.ok)throw Error(j.error||'Spróbuj ponownie.');msg.textContent=j.message;form.querySelector('input[type=email]').value='';}catch(err){msg.textContent=err.message;}finally{b.disabled=false;}
 };
}
function exportCsv(){
 let rows,name;
 if(state.view==='raporty'){name='raporty';rows=[['Obszar','Miesiąc','Rodzaj','Osoby','Zakłady','Źródło'],...D.official.filter(r=>r.area===state.area&&r.period.startsWith(state.year)).map(r=>[r.area,r.period,r.kind==='plan'?'Zgłoszone':'Dokonane',r.people,r.firms,r.source])];}
 else if(state.view==='europa'&&state.euMetric==='jobs'){name='europa-etaty';rows=[['Kraj','Miesiąc','Zapowiedziane redukcje','Zapowiedziany wzrost','Zdarzenia','Źródło'],...Object.entries(D.ermEU).map(([c,r])=>[country(c),'2026-10',r.loss,r.gain,r.n,r.url])];}
 else if(state.view==='europa'){name='europa';rows=[['Kraj','Miesiąc','Stopa bezrobocia (%)','Zbiór'],...Object.keys(D.euro).map(c=>[country(c),state.euroMonth,D.euro[c][state.euroMonth]??'','Eurostat une_rt_m'])];}
 else{name='zdarzenia';rows=[['Firma','Ogłoszenie','Kierunek','Rodzaj','Miejsca pracy','Górna granica przedziału','Miasto','Województwo','Branża','Źródło'],...eventRows().map(e=>[e.name,e.date,e.kind==='loss'?'Redukcja':'Wzrost',e.type,e.count,e.max??'',e.city,e.region?regName(e.region):'',e.sector,e.url])];}
 const clean=v=>{let s=String(v);if(/^[=+@\-\t\r]/.test(s))s="'"+s;return '"'+s.replace(/"/g,'""')+'"';};
 const blob=new Blob(['\uFEFF'+rows.map(r=>r.map(clean).join(';')).join('\r\n')],{type:'text/csv;charset=utf-8'}),a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='etatograf-'+name+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
}
const filterKeys=['period','region','sector','area','year','euroMonth','country','control','firm'];
function bindControls(){
 for(const k of filterKeys){const node=document.getElementById(k);if(node)node.onchange=e=>{state[k]=e.target.value;state.limit=10;resetMap();render();document.getElementById(k)?.focus();};}
 const s=$('#search');if(s)s.oninput=e=>{state.search=e.target.value;state.limit=10;render();const box=$('#search');box.focus();box.setSelectionRange(box.value.length,box.value.length);};
}
let observer=null;
function bindMap(){
 observer?.disconnect();const box=$('.mapbox');if(!box)return;const svg=box.querySelector('svg.atlas'),tip=box.querySelector('.geo-tip'),europe=state.view==='europa';
 function resize(){const {width:w,height:h}=box.getBoundingClientRect();if(!(w&&h))return;const asp=w/h,baseH=europe?425:485,baseW=europe?565:520;const vh=Math.max(baseH,baseW/asp)/state.zoom,vw=vh*asp;const cx=europe?state.cx-30:state.cx,cy=europe?state.cy-15:state.cy;svg.setAttribute('viewBox',[cx-vw/2,cy-vh/2,vw,vh].join(' '));}
 resize();if(typeof ResizeObserver!=='undefined'){observer=new ResizeObserver(resize);observer.observe(box);}
 box.querySelectorAll('.zoom button').forEach(b=>b.onclick=e=>{e.stopPropagation();if(b.dataset.act==='extent')resetMap();else state.zoom=Math.max(1,Math.min(5,state.zoom*(b.dataset.act==='plus'?1.45:1/1.45)));resize();});
 svg.onpointermove=e=>{if(drag&&state.zoom>1){const ratio=svg.viewBox.baseVal.width/box.clientWidth;let dx=e.clientX-drag.x,dy=e.clientY-drag.y;if(Math.abs(dx)+Math.abs(dy)>1)drag.moved=true;if(drag.moved){state.cx=Math.max(45,Math.min(655,state.cx-dx*ratio));state.cy=Math.max(-30,Math.min(495,state.cy-dy*ratio));drag.x=e.clientX;drag.y=e.clientY;resize();tip.hidden=true;return;}}
  const el=e.target.closest('[data-tip]');if(!el){tip.hidden=true;return;}tip.textContent=el.dataset.tip;tip.hidden=false;const b=box.getBoundingClientRect();tip.style.left=Math.max(6,Math.min(e.clientX-b.left+10,box.clientWidth-tip.offsetWidth-4))+'px';tip.style.top=Math.max(4,e.clientY-b.top-32)+'px';};
 let drag=null;svg.onpointerdown=e=>{if(state.zoom>1){drag={x:e.clientX,y:e.clientY,moved:false};}};svg.onpointerup=()=>{if(drag?.moved){svg.addEventListener('click',e=>e.stopPropagation(),{once:true,capture:true});}drag=null;};svg.onpointerleave=()=>{tip.hidden=true;drag=null;};
 svg.addEventListener('keydown',keyOpen);
}
document.addEventListener('click',e=>{
 let el=e.target.closest('[data-act],[data-event],[data-pins],[data-region],[data-country],[data-firm]');if(!el)return;
 if(el.dataset.event){showEvent(el.dataset.event);return;}
 if(el.dataset.pins){let ids=el.dataset.pins.split(',');if(ids.length===1)showEvent(ids[0]);else showDialog('<div class="kicker">Zdarzenia w miejscowości</div><h2>'+esc(D.events.find(r=>r.id===ids[0]).city)+'</h2>'+ids.map(id=>{let r=D.events.find(x=>x.id===id);return '<p><button class="row-btn" data-event="'+id+'">'+esc(r.name)+' · '+nf(r.count)+' '+icon('arrow')+'</button></p>';}).join(''));return;}
 if(el.dataset.firm){state.firm=el.dataset.firm;render();return;}
 if(el.dataset.country){if(el.dataset.country!=='PL')state.country=el.dataset.country;else if(state.view==='europa'&&state.euMetric==='rate')showDialog('<div class="kicker">Eurostat</div><h2>Polska</h2><div class="detail-num">'+pct(D.euro.PL[state.euroMonth])+'</div><p>'+longMonth(state.euroMonth)+' · stopa bezrobocia, dane wyrównane sezonowo.</p>');render();return;}
 if(el.dataset.region){if(state.view==='mapa'){state.region=state.region===el.dataset.region?'':el.dataset.region;state.limit=10;render();}return;}
 switch(el.dataset.act){
  case 'capital-control':state.capMetric='control';break;case 'capital-flow':state.capMetric='flow';break;case 'points':state.mode='map';break;case 'regions':state.mode='regions';break;case 'eu-jobs':state.euMetric='jobs';if(state.country==='EU27_2020')state.country='DE';break;case 'eu-rate':state.euMetric='rate';break;case 'loss':case 'gain':state.kind=el.dataset.act;state.limit=10;break;
  case 'clear':Object.assign(state,{sector:'',region:'',search:'',period:'3',limit:10});resetMap();break;
  case 'sort-date':state.sort='date';break;case 'sort-count':state.sort='count';break;
  case 'more':state.limit+=20;break;case 'csv':exportCsv();return;
  case 'method':showDialog('<div class="kicker">Definicja wskaźnika</div><h2>Jak liczymy zapowiedzi</h2><p>Sumujemy miejsca pracy z wpisów spełniających wybrane filtry. Przedziały wnoszą do sumy dolną wartość. Plany ogólnopolskie są uwzględniane raz. Źródłem faktycznie dokonanych zwolnień są odrębne raporty urzędów.</p><a href="#raporty" onclick="document.querySelector(\'dialog\').close()">Zobacz raporty urzędów →</a>');return;
  default:return;
 }render();
});
$('#alerts').innerHTML=icon('bell')+'Alerty';
if (isLocalBackend()) $('#alerts').onclick=e=>{ if (D.backend && D.mail) { e.preventDefault(); showAlerts(); } };
$('#dismiss').innerHTML=icon('x');$('#dismiss').onclick=()=>dlg.close();dlg.addEventListener('close',()=>lastTrigger?.focus());dlg.onclick=e=>{if(e.target===dlg){const r=dlg.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)dlg.close();}};
window.addEventListener('hashchange',initRoute);initRoute();
async function synchronize(){if(!isLocalBackend())return;try{const r=await fetch('/api/atlas',{cache:'no-store'});if(!r.ok)return;const j=await r.json();D={...D,...j,backend:true};if(!dlg.open&&!['INPUT','SELECT'].includes(document.activeElement?.tagName))render();}catch{/* The checked-in atlas remains available offline. */}}
if (isLocalBackend()) { synchronize(); setInterval(synchronize,300000); }
