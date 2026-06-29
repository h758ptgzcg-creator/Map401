/* ===========================================================================
   Drill Note (MUE401) - logique client (version statique pour GitHub Pages)
   Etat persiste dans localStorage ; rendu selon body[data-page].
   =========================================================================== */
(function(){
  "use strict";

  var STORAGE_KEY = "drillnote_mue401_v1";
  var ADMIN_SESSION_KEY = "drillnote_admin_ok";
  // Mot de passe administrateur (page Reglages).
  // NOTE : verification client-side ; ce n'est pas une protection reelle,
  // simplement un garde-fou visuel pour eviter les acces accidentels.
  var ADMIN_PASSWORD = "admin";

  var PAGE = document.body.getAttribute("data-page");

  /* --- Constantes de design --- */
  /* 5 couleurs tres voyantes : rouge, jaune poussin, orange, bleu ciel, vert pomme */
  var COLORS = ["#ff3b30", "#ffe14d", "#ff8c00", "#38bdf8", "#84cc16"];
  var COLOR_NAMES = {
    "#ff3b30":"Rouge", "#ffe14d":"Jaune poussin", "#ff8c00":"Orange",
    "#38bdf8":"Bleu ciel", "#84cc16":"Vert pomme"
  };
  var AVATARS = ["\uD83D\uDE00","\uD83E\uDD16","\uD83D\uDC31","\uD83D\uDC36",
    "\uD83E\uDD8A","\uD83D\uDC32","\uD83E\uDD84","\uD83D\uDC38","\uD83D\uDC27",
    "\uD83E\uDD89","\uD83D\uDC1D","\uD83C\uDF1F","\uD83D\uDE80","\uD83C\uDFB8",
    "\uD83C\uDFB5","\uD83C\uDF93","\uD83E\uDDE9","\uD83C\uDFAF","\uD83E\uDD81",
    "\uD83D\uDC2F","\uD83D\uDC3C","\uD83E\uDD9C","\uD83E\uDD86","\uD83D\uDC25"];

  var DEFAULT_RESOURCES = [
    {name:"Ressources", link:"", priority:true},
    {name:"Exercices m\u00e9lo", link:""},
    {name:"Exercices harm", link:""},
    {name:"Exercices D2-D3-D4", link:""},
    {name:"Autre 1", link:""},
    {name:"Autre 2", link:""}
  ];

  /* --- Etat par defaut --- */
  function defaultState(){
    var students = [];
    for(var i=0;i<25;i++){
      students.push({
        id:"s"+(i+1),
        name:"\u00C9tudiant "+(i+1),
        avatar:AVATARS[i % AVATARS.length],
        color:COLORS[i % COLORS.length],
        level:0
      });
    }
    var bornes = [];
    for(var b=0;b<15;b++){
      bornes.push({id:"b"+(b+1), name:"Borne "+(b+1), color:"#ffffff", link:""});
    }
    var resources = DEFAULT_RESOURCES.map(function(r){
      return {name:r.name, link:r.link, priority:!!r.priority};
    });
    return {students:students, bornes:bornes, resources:resources};
  }

  /* --- Chargement / sauvegarde --- */
  var state = loadState();

  function loadState(){
    try{
      var raw = localStorage.getItem(STORAGE_KEY);
      if(!raw) return defaultState();
      var s = JSON.parse(raw);
      if(!s.students || !s.bornes) return defaultState();
      if(!s.resources) s.resources = defaultState().resources;
      return s;
    }catch(e){ return defaultState(); }
  }
  function saveState(){
    try{ localStorage.setItem(STORAGE_KEY, JSON.stringify(state)); }
    catch(e){ console.warn("localStorage indisponible", e); }
  }

  // Synchronisation entre onglets / pages
  window.addEventListener("storage", function(e){
    if(e.key === STORAGE_KEY){ state = loadState(); renderCurrent(); }
  });

  /* --- Utilitaires --- */
  function clamp(v,min,max){ return Math.max(min, Math.min(max, v)); }
  function $(sel,ctx){ return (ctx||document).querySelector(sel); }
  function getStudent(id){
    for(var i=0;i<state.students.length;i++){
      if(state.students[i].id===id) return state.students[i];
    }
    return null;
  }
  function maxLevel(){ return Math.max(0, state.bornes.length-1); }

  // Construit l'URL absolue de la page Carte (index.html) en se basant sur
  // l'emplacement actuel : compatible GitHub Pages et serveurs sous-repertoire.
  function mapPageUrl(){
    var base = window.location.href.split("#")[0].split("?")[0];
    base = base.replace(/[^/]*$/, ""); // retire le nom de fichier eventuel
    return base + "index.html";
  }

  /* =========================================================================
     SECTION BAS DE PAGE (editeur d'avatar) - pages map & overview
     ========================================================================= */
  var selectedId = null;

  function buildColorChoices(container, student){
    container.innerHTML = "";
    COLORS.forEach(function(c){
      var b = document.createElement("button");
      b.type="button"; b.style.background=c;
      b.setAttribute("aria-label", COLOR_NAMES[c] || ("Couleur "+c));
      b.title = COLOR_NAMES[c] || c;
      if(student.color===c) b.className="active";
      b.addEventListener("click", function(){
        student.color = c; saveState(); openPanel(student.id); renderCurrent();
      });
      container.appendChild(b);
    });
  }
  function buildAvatarChoices(container, student){
    container.innerHTML = "";
    AVATARS.forEach(function(a){
      var b = document.createElement("button");
      b.type="button"; b.textContent=a; b.setAttribute("aria-label","Avatar "+a);
      if(student.avatar===a) b.className="active";
      b.addEventListener("click", function(){
        student.avatar = a; saveState(); openPanel(student.id); renderCurrent();
      });
      container.appendChild(b);
    });
  }

  function openPanel(id){
    var panel = $("#studentPanel");
    if(!panel) return;
    var st = getStudent(id);
    if(!st) return;
    selectedId = id;
    panel.hidden = false;
    $("#spAvatar").textContent = st.avatar;
    $("#spAvatar").style.background = st.color;
    $("#spName").textContent = st.name;
    $("#spLevel").textContent = "Borne "+(st.level+1)+" / "+state.bornes.length;
    var link = mapPageUrl() + "?student=" + encodeURIComponent(st.id);
    $("#spLink").value = link;
    buildColorChoices($("#spColorChoices"), st);
    buildAvatarChoices($("#spAvatarChoices"), st);
    markSelection();
    adjustForPanel();
  }

  // Reserve en bas de page la hauteur du panneau ouvert pour que le chemin
  // (et les avatars) ne soient jamais masques derriere lui.
  function adjustForPanel(){
    var panel = $("#studentPanel");
    var h = (panel && !panel.hidden) ? panel.offsetHeight : 0;
    document.body.style.paddingBottom = h ? (h + 12) + "px" : "";
  }

  function markSelection(){
    var all = document.querySelectorAll(".avatar, .pastille");
    for(var i=0;i<all.length;i++){
      all[i].classList.toggle("selected", all[i].getAttribute("data-id")===selectedId);
    }
  }

  function wirePanel(){
    var panel = $("#studentPanel");
    if(!panel) return;
    $("#spClose").addEventListener("click", function(){
      panel.hidden = true; selectedId=null; markSelection(); adjustForPanel();
    });
    $("#spForward").addEventListener("click", function(){
      var st=getStudent(selectedId); if(!st)return;
      st.level = clamp(st.level+1,0,maxLevel()); saveState(); openPanel(st.id); renderCurrent();
    });
    $("#spBack").addEventListener("click", function(){
      var st=getStudent(selectedId); if(!st)return;
      st.level = clamp(st.level-1,0,maxLevel()); saveState(); openPanel(st.id); renderCurrent();
    });
    $("#spCopy").addEventListener("click", function(){
      var input=$("#spLink"); input.select();
      var done = function(){ $("#spCopyHint").textContent="Lien copi\u00e9 \u2713";
        setTimeout(function(){ $("#spCopyHint").textContent=""; },2500); };
      if(navigator.clipboard && navigator.clipboard.writeText){
        navigator.clipboard.writeText(input.value).then(done, function(){
          try{document.execCommand("copy");done();}catch(e){}
        });
      }else{ try{document.execCommand("copy");done();}catch(e){} }
    });
  }

  /* =========================================================================
     PAGE 1 - CARTE (route en serpentin)
     ========================================================================= */
  function columnsForWidth(w){
    if(w < 480) return 2;
    if(w < 768) return 3;
    if(w < 1024) return 4;
    return 5;
  }

  function renderResources(){
    var list = $("#resourceList");
    if(!list) return;
    list.innerHTML = "";
    state.resources.forEach(function(r, i){
      var a = document.createElement("a");
      a.className = "rp-item" + (r.priority ? " priority" : "");
      a.href = r.link || "#";
      if(r.link){ a.target="_blank"; a.rel="noopener"; }
      else { a.setAttribute("aria-disabled","true");
             a.addEventListener("click",function(e){e.preventDefault();}); }
      a.innerHTML = '<span class="rp-num" aria-hidden="true">'+(i+1)+'</span>'+
        '<span>'+escapeHtml(r.name)+'</span>';
      list.appendChild(a);
    });
  }

  function renderMap(){
    renderResources();
    var container = $("#routeContainer");
    if(!container) return;
    var bornesLayer = $("#bornesLayer");
    var avatarsLayer = $("#avatarsLayer");
    var svg = $("#routePath");
    bornesLayer.innerHTML = "";
    avatarsLayer.innerHTML = "";

    var n = state.bornes.length;
    if(n===0){ svg.innerHTML=""; return; }
    var cols = columnsForWidth(window.innerWidth);
    var rows = Math.ceil(n / cols);

    var W = container.clientWidth || 600;
    var rowH = 150;
    var topPad = 120;            // espace au-dessus de la 1re rangee pour les avatars
    var H = topPad + rows * rowH;
    container.style.minHeight = H + "px";
    svg.setAttribute("viewBox", "0 0 "+W+" "+H);

    var pts = [];
    function posOf(i){
      var row = Math.floor(i/cols);
      var inRow = i % cols;
      var col = (row % 2 === 0) ? inRow : (cols-1-inRow);
      var x = (col + 0.5) / cols * W;
      var y = topPad + row * rowH + rowH / 2;
      return {x:x, y:y, row:row};
    }
    for(var i=0;i<n;i++){ pts.push(posOf(i)); }

    // Trace de la route (serpentin) en noir et blanc
    var d = "";
    for(var k=0;k<pts.length;k++){
      d += (k===0?"M":"L") + pts[k].x.toFixed(1) + " " + pts[k].y.toFixed(1) + " ";
    }
    svg.innerHTML =
      '<path d="'+d+'" fill="none" stroke="#fff" stroke-width="26" '+
        'stroke-linejoin="round" stroke-linecap="round"/>'+
      '<path d="'+d+'" fill="none" stroke="#111" stroke-width="18" '+
        'stroke-linejoin="round" stroke-linecap="round"/>'+
      '<path d="'+d+'" fill="none" stroke="#fff" stroke-width="2.5" '+
        'stroke-dasharray="10 12" stroke-linecap="round"/>';

    // Bornes
    state.bornes.forEach(function(b, i){
      var p = pts[i];
      var el = document.createElement(b.link ? "a" : "div");
      el.className = "borne" + (b.link ? " has-link" : "");
      el.style.left = p.x + "px";
      el.style.top = p.y + "px";
      if(b.color && b.color.toLowerCase() !== "#ffffff"){
        el.style.background = b.color;
      }
      if(b.link){
        el.href = b.link; el.target="_blank"; el.rel="noopener";
        el.setAttribute("aria-label", "Borne "+(i+1)+" "+b.name+" (ouvre un lien)");
      }
      el.innerHTML = '<span class="b-num">'+(i+1)+'</span>'+
        '<span class="b-name">'+escapeHtml(b.name)+'</span>';
      bornesLayer.appendChild(el);
    });

    // Avatars groupes par borne (au-dessus de la route)
    var byLevel = {};
    state.students.forEach(function(s){
      var lvl = clamp(s.level, 0, n-1);
      (byLevel[lvl] = byLevel[lvl] || []).push(s);
    });
    var colW = W / cols;
    var borneHalf = (window.innerWidth < 480 ? 60 : 74) / 2;
    Object.keys(byLevel).forEach(function(lvlKey){
      var lvl = parseInt(lvlKey,10);
      var group = byLevel[lvl];
      var p = pts[lvl];
      var count = group.length;

      // Repartition compacte : au plus 4 rangees, taille ajustee au nombre
      var maxRows = 4;
      var perRow = Math.ceil(count / maxRows);
      var clusterRows = Math.ceil(count / perRow);
      var availH = (p.row === 0 ? topPad + 30 : rowH * 0.62);
      var sizeW = (colW * 1.45) / perRow - 5;     // contrainte horizontale
      var sizeH = availH / clusterRows - 6;       // contrainte verticale
      var size = Math.max(15, Math.min(40, Math.floor(Math.min(sizeW, sizeH))));
      var spX = size + 5;
      var spY = size + 6;

      group.forEach(function(s, idx){
        var r = Math.floor(idx / perRow);          // 0 = rangee du haut
        var c = idx % perRow;
        var itemsInRow = Math.min(perRow, count - r * perRow);
        var offsetX = (c - (itemsInRow - 1) / 2) * spX;
        var top = (p.y - borneHalf - 4) - (clusterRows - 1 - r) * spY;
        var btn = document.createElement("button");
        btn.className = "avatar";
        btn.type = "button";
        btn.setAttribute("data-id", s.id);
        btn.setAttribute("aria-label", s.name + ", borne " + (lvl + 1));
        btn.style.setProperty("--dot", size + "px");
        btn.style.left = (p.x + offsetX) + "px";
        btn.style.top = top + "px";
        btn.innerHTML =
          '<span class="av-dot" style="background:'+s.color+'">'+s.avatar+'</span>'+
          '<span class="av-name">'+escapeHtml(s.name)+'</span>';
        btn.addEventListener("click", function(){ openPanel(s.id); });
        avatarsLayer.appendChild(btn);
      });
    });
    markSelection();
  }

  /* =========================================================================
     PAGE 2 - VUE D'ENSEMBLE
     ========================================================================= */
  function renderOverview(){
    var grid = $("#pastillesGrid");
    if(!grid) return;
    var sortSelect = $("#sortSelect");
    var sortMode = sortSelect ? sortSelect.value : "none";

    // Groupage des couleurs : toujours base sur l'avancement (decroissant)
    var ranked = state.students.slice().sort(function(a,b){ return b.level - a.level; });
    var n = ranked.length;
    var topCount = Math.round(n * 0.2);
    var lowCount = Math.round(n * 0.2);
    var groupOf = {};
    ranked.forEach(function(s, i){
      if(i < topCount) groupOf[s.id] = "A";
      else if(i >= n - lowCount) groupOf[s.id] = "C";
      else groupOf[s.id] = "B";
    });
    var groupColor = {A:"var(--grpA)", B:"var(--grpB)", C:"var(--grpC)"};

    // Tri de l'affichage selon l'option choisie
    var list = state.students.slice();
    if(sortMode === "level"){
      list.sort(function(a,b){ return b.level - a.level; });
    } else if(sortMode === "name"){
      list.sort(function(a,b){ return a.name.localeCompare(b.name, "fr", {sensitivity:"base"}); });
    } else if(sortMode === "color"){
      var order = {};
      COLORS.forEach(function(c,i){ order[c]=i; });
      list.sort(function(a,b){
        var d = (order[a.color]===undefined?99:order[a.color]) -
                (order[b.color]===undefined?99:order[b.color]);
        return d !== 0 ? d : a.name.localeCompare(b.name, "fr");
      });
    }

    // Mode couleur : on affiche les couleurs choisies (section bas de page)
    var byColor = (sortMode === "color");

    // Legende
    var legend = $("#legend");
    if(byColor){
      var lg = '<span class="legend-cap">Couleurs choisies</span>';
      COLORS.forEach(function(c){
        lg += '<span class="legend-pair"><span class="legend-swatch" '+
          'style="background:'+c+'"></span>'+escapeHtml(COLOR_NAMES[c]||"")+'</span>';
      });
      legend.innerHTML = lg;
    } else {
      legend.innerHTML =
        '<span class="legend-cap">Avancement</span>'+
        legendItem("var(--grpC)")+
        legendItem("var(--grpB)")+
        legendItem("var(--grpA)")+
        '<span class="legend-arrow" aria-hidden="true">&#8594;</span>';
    }

    grid.innerHTML = "";
    list.forEach(function(s){
      var g = groupOf[s.id] || "B";
      var pct = state.bornes.length>1 ? Math.round(s.level/(state.bornes.length-1)*100) : 0;
      var btn = document.createElement("button");
      btn.className = "pastille";
      btn.type = "button";
      btn.setAttribute("data-id", s.id);
      if(byColor){
        btn.style.background = s.color;
        btn.style.color = textOn(s.color);
      } else {
        btn.style.background = groupColor[g];
        btn.style.color = "#fff";
      }
      btn.setAttribute("aria-label", s.name+", borne "+(s.level+1)+" sur "+state.bornes.length);
      btn.innerHTML =
        '<div class="p-top"><span class="p-emoji">'+s.avatar+'</span>'+
        '<span class="p-name">'+escapeHtml(s.name)+'</span></div>'+
        '<div class="p-level">Borne '+(s.level+1)+' / '+state.bornes.length+'</div>'+
        '<div class="p-bar"><i style="width:'+pct+'%"></i></div>';
      btn.addEventListener("click", function(){ openPanel(s.id); });
      grid.appendChild(btn);
    });
    markSelection();
  }
  function legendItem(color){
    return '<span class="legend-swatch" style="background:'+color+'"></span>';
  }
  /* Choisit noir ou blanc selon la luminance, pour la lisibilite (WCAG) */
  function textOn(hex){
    var h = (hex||"#000").replace("#","");
    if(h.length===3){ h = h[0]+h[0]+h[1]+h[1]+h[2]+h[2]; }
    var r=parseInt(h.substr(0,2),16), g=parseInt(h.substr(2,2),16), b=parseInt(h.substr(4,2),16);
    var lum = (0.299*r + 0.587*g + 0.114*b) / 255;
    return lum > 0.6 ? "#1d1d1f" : "#ffffff";
  }

  /* =========================================================================
     PAGE 3 - REGLAGES
     ========================================================================= */
  function isAdmin(){
    try { return sessionStorage.getItem(ADMIN_SESSION_KEY) === "1"; }
    catch(e){ return false; }
  }
  function setAdmin(ok){
    try {
      if(ok) sessionStorage.setItem(ADMIN_SESSION_KEY, "1");
      else sessionStorage.removeItem(ADMIN_SESSION_KEY);
    } catch(e){}
  }

  function showSettingsView(){
    var login = $("#loginView");
    var settings = $("#settingsView");
    if(!login || !settings) return;
    if(isAdmin()){
      login.hidden = true;
      settings.hidden = false;
      renderSettings();
    } else {
      login.hidden = false;
      settings.hidden = true;
    }
  }

  function renderSettings(){
    var pList = $("#participantsList");
    if(!pList) return;

    // Section 1 - participants
    pList.innerHTML = "";
    state.students.forEach(function(s, i){
      var row = document.createElement("div");
      row.className = "row-item";
      row.innerHTML = '<span class="idx">'+(i+1)+'</span>';
      var inp = document.createElement("input");
      inp.type="text"; inp.value=s.name; inp.setAttribute("aria-label","Nom de l'\u00e9tudiant "+(i+1));
      inp.addEventListener("input", function(){ s.name=inp.value; saveState(); });
      var del = document.createElement("button");
      del.className="btn btn-danger"; del.type="button"; del.textContent="Supprimer";
      del.setAttribute("aria-label","Supprimer "+s.name);
      del.addEventListener("click", function(){
        state.students.splice(i,1); saveState(); renderSettings();
      });
      row.appendChild(inp); row.appendChild(del);
      pList.appendChild(row);
    });

    // Section 2 - bornes
    var bList = $("#bornesList");
    bList.innerHTML = "";
    state.bornes.forEach(function(b, i){
      var row = document.createElement("div");
      row.className = "row-item";
      row.innerHTML = '<span class="idx">'+(i+1)+'</span>';
      var inp = document.createElement("input");
      inp.type="text"; inp.value=b.name; inp.setAttribute("aria-label","Nom de la borne "+(i+1));
      inp.addEventListener("input", function(){ b.name=inp.value; saveState(); });
      var col = document.createElement("input");
      col.type="color"; col.value=(b.color||"#ffffff"); col.setAttribute("aria-label","Couleur de la borne "+(i+1));
      col.addEventListener("input", function(){ b.color=col.value; saveState(); });
      var del = document.createElement("button");
      del.className="btn btn-danger"; del.type="button"; del.textContent="Supprimer";
      del.addEventListener("click", function(){
        state.bornes.splice(i,1);
        // garder les niveaux des etudiants dans les bornes
        state.students.forEach(function(s){ s.level = clamp(s.level,0,Math.max(0,state.bornes.length-1)); });
        saveState(); renderSettings();
      });
      row.appendChild(inp); row.appendChild(col); row.appendChild(del);
      bList.appendChild(row);
    });

    // Section 3 - liens des bornes (synchronise avec section 2)
    var lList = $("#borneLinksList");
    lList.innerHTML = "";
    state.bornes.forEach(function(b, i){
      var row = document.createElement("div");
      row.className = "row-item";
      row.innerHTML = '<span class="idx">'+(i+1)+'</span>';
      var label = document.createElement("span");
      label.textContent = b.name; label.style.minWidth="90px"; label.style.fontWeight="600";
      var inp = document.createElement("input");
      inp.type="url"; inp.value=b.link||""; inp.placeholder="https://...";
      inp.setAttribute("aria-label","Lien de la borne "+(i+1));
      inp.addEventListener("input", function(){ b.link=inp.value.trim(); saveState(); });
      row.appendChild(label); row.appendChild(inp);
      lList.appendChild(row);
    });

    // Section 4 - ressources panneau lateral
    var rList = $("#resourceSettingsList");
    if(rList){
      rList.innerHTML = "";
      state.resources.forEach(function(r, i){
        var row = document.createElement("div");
        row.className = "row-item";
        row.innerHTML = '<span class="idx">'+(i+1)+'</span>';
        var nameInp = document.createElement("input");
        nameInp.type="text"; nameInp.value=r.name; nameInp.setAttribute("aria-label","Nom de la ressource "+(i+1));
        nameInp.addEventListener("input", function(){ r.name=nameInp.value; saveState(); });
        var linkInp = document.createElement("input");
        linkInp.type="url"; linkInp.value=r.link||""; linkInp.placeholder="https://...";
        linkInp.setAttribute("aria-label","Lien de la ressource "+(i+1));
        linkInp.addEventListener("input", function(){ r.link=linkInp.value.trim(); saveState(); });
        var del = document.createElement("button");
        del.className="btn btn-danger"; del.type="button"; del.textContent="Supprimer";
        del.setAttribute("aria-label","Supprimer la ressource "+(i+1));
        del.addEventListener("click", function(){
          state.resources.splice(i,1); saveState(); renderSettings();
        });
        row.appendChild(nameInp); row.appendChild(linkInp); row.appendChild(del);
        rList.appendChild(row);
      });
    }
  }

  function wireSettings(){
    // Formulaire de connexion
    var form = $("#loginForm");
    if(form){
      form.addEventListener("submit", function(e){
        e.preventDefault();
        var pwd = $("#pwd").value;
        var err = $("#loginError");
        if(pwd === ADMIN_PASSWORD){
          setAdmin(true);
          if(err) err.hidden = true;
          showSettingsView();
        } else {
          if(err) err.hidden = false;
          $("#pwd").value = "";
          $("#pwd").focus();
        }
      });
    }
    // Deconnexion
    var logoutBtn = $("#logoutBtn");
    if(logoutBtn){
      logoutBtn.addEventListener("click", function(){
        setAdmin(false);
        showSettingsView();
      });
    }
    // Boutons d'ajout / reset (uniquement si la vue admin est presente)
    var add = $("#addStudent");
    if(add){
      add.addEventListener("click", function(){
        var idn = "s"+Date.now();
        state.students.push({id:idn, name:"\u00C9tudiant "+(state.students.length+1),
          avatar:AVATARS[state.students.length % AVATARS.length],
          color:COLORS[state.students.length % COLORS.length], level:0});
        saveState(); renderSettings();
      });
    }
    var addB = $("#addBorne");
    if(addB){
      addB.addEventListener("click", function(){
        state.bornes.push({id:"b"+Date.now(), name:"Borne "+(state.bornes.length+1),
          color:"#ffffff", link:""});
        saveState(); renderSettings();
      });
    }
    var addRes = $("#addResource");
    if(addRes){
      addRes.addEventListener("click", function(){
        state.resources.push({name:"Ressource "+(state.resources.length+1), link:"", priority:false});
        saveState(); renderSettings();
      });
    }
    var resetBtn = $("#resetBtn");
    if(resetBtn){
      resetBtn.addEventListener("click", function(){
        if(confirm("R\u00e9initialiser toutes les donn\u00e9es ? Cette action est irr\u00e9versible.")){
          state = defaultState(); saveState(); renderSettings();
        }
      });
    }
  }

  /* =========================================================================
     OUTILS / INIT
     ========================================================================= */
  function escapeHtml(str){
    return String(str).replace(/[&<>"']/g, function(c){
      return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c];
    });
  }

  function renderCurrent(){
    if(PAGE==="map") renderMap();
    else if(PAGE==="overview") renderOverview();
    else if(PAGE==="settings"){
      // ne render la liste que si on est connecte
      if(isAdmin()) renderSettings();
    }
  }

  // Param URL ?student=id -> ouvre l'avatar
  function applyStudentParam(){
    var params = new URLSearchParams(window.location.search);
    var sid = params.get("student");
    if(sid && getStudent(sid)){ openPanel(sid); }
  }

  document.addEventListener("DOMContentLoaded", function(){
    wirePanel();
    if(PAGE==="overview"){
      var t = $("#sortSelect");
      if(t) t.addEventListener("change", renderOverview);
    }
    if(PAGE==="settings"){
      wireSettings();
      showSettingsView();
    } else {
      renderCurrent();
    }
    if(PAGE==="map" || PAGE==="overview"){ applyStudentParam(); }
    if(PAGE==="map"){
      var rt;
      window.addEventListener("resize", function(){
        clearTimeout(rt); rt=setTimeout(function(){ renderMap(); adjustForPanel(); }, 120);
      });
    }
    if(PAGE==="overview"){
      var ro;
      window.addEventListener("resize", function(){
        clearTimeout(ro); ro=setTimeout(adjustForPanel, 120);
      });
    }
  });
})();
