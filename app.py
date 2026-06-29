# -*- coding: utf-8 -*-
# =============================================================================
#  Drill Note (MUE401) - T.Pilote/A.Cayer
#  Carte de progression pedagogique (course / parcours en serpentin)
# =============================================================================
#
#  LANCEMENT / INSTALLATION
#  ------------------------
#  1. (Optionnel) Creer un environnement virtuel :
#        python3 -m venv venv
#        source venv/bin/activate        (Windows : venv\Scripts\activate)
#
#  2. Installer la dependance unique :
#        pip install flask
#
#  3. Lancer le serveur :
#        python app.py
#
#  4. Ouvrir dans n'importe quel navigateur (Chrome, Firefox, Safari,
#     DuckDuckGo, Edge...) :
#        http://127.0.0.1:5050/
#
#     Pour ouvrir directement sur un avatar precis :
#        http://127.0.0.1:5050/?student=ID
#
#     (Le port 5050 evite le conflit avec "AirPlay Receiver" de macOS qui
#      occupe le port 5000. Changez PORT plus bas au besoin.)
#
#  PAGES
#  -----
#    /          -> Carte de progression (route en serpentin + avatars)
#    /overview  -> Vue d'ensemble des etudiants (pastilles + tri)
#    /settings  -> Reglages administrateur (protege par mot de passe)
#
#  MOT DE PASSE ADMIN par defaut : admin   (modifiable ci-dessous)
#
#  PERSISTANCE
#  -----------
#  Toutes les donnees (etudiants, bornes, liens, couleurs, avancement)
#  sont sauvegardees AUTOMATIQUEMENT dans le localStorage du navigateur.
#  Note : le localStorage est propre a chaque navigateur/appareil. Pour un
#  partage temps reel multi-appareils, il faudrait un backend partage ;
#  ici la persistance localStorage est implementee selon la specification.
# =============================================================================

from flask import Flask, Response, request, session, redirect, url_for

app = Flask(__name__)
app.secret_key = "drill-note-mue401-secret-key-change-me"

# --- Mot de passe de la page Reglages -------------------------------------
ADMIN_PASSWORD = "admin"


# =============================================================================
#  GABARIT HTML COMMUN
# =============================================================================
def render_page(title, page_id, body):
    """Construit un document HTML complet (sans Jinja pour eviter les
    conflits avec les accolades du JS)."""
    nav_items = [
        ("/", "Carte", "map"),
        ("/overview", "Vue d'ensemble", "overview"),
        ("/settings", "Reglages", "settings"),
    ]
    nav_html = ""
    for href, label, pid in nav_items:
        active = ' aria-current="page"' if pid == page_id else ""
        cls = "nav-link active" if pid == page_id else "nav-link"
        nav_html += (
            '<a class="' + cls + '" href="' + href + '"' + active + ">"
            + label + "</a>"
        )

    return (
        "<!DOCTYPE html>"
        '<html lang="fr">'
        "<head>"
        '<meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<meta name="theme-color" content="#1d1d1f">'
        "<title>" + title + "</title>"
        '<link rel="stylesheet" href="/app.css">'
        '<link rel="icon" href="data:image/svg+xml,'
        "%3Csvg xmlns=&#39;http://www.w3.org/2000/svg&#39; "
        "viewBox=&#39;0 0 100 100&#39;%3E%3Ctext y=&#39;.9em&#39; "
        "font-size=&#39;90&#39;%3E%F0%9F%8F%81%3C/text%3E%3C/svg%3E\">"
        "</head>"
        '<body data-page="' + page_id + '">'
        '<a class="skip-link" href="#main">Aller au contenu</a>'
        "<header class=\"app-header\">"
        '<div class="brand">'
        '<span class="brand-flag" aria-hidden="true">&#127937;</span>'
        '<span class="brand-text">Drill Note <span class="brand-sub">'
        "(MUE401) &mdash; T.Pilote / A.Cayer</span></span>"
        "</div>"
        '<nav class="app-nav" aria-label="Navigation principale">'
        + nav_html +
        "</nav>"
        "</header>"
        '<main id="main">' + body + "</main>"
        '<script src="/app.js"></script>'
        "</body></html>"
    )


# =============================================================================
#  SECTION BAS DE PAGE (editeur d'avatar) - partagee Page 1 & Page 2
# =============================================================================
STUDENT_PANEL = """
<section id="studentPanel" class="student-panel" aria-live="polite" hidden>
  <div class="sp-inner">
    <button class="sp-close" id="spClose" aria-label="Fermer le panneau">&times;</button>

    <!-- Ligne 1 : toutes les infos sauf couleur et image d'avatar -->
    <div class="sp-row sp-row1">
      <div class="sp-head">
        <span class="sp-avatar" id="spAvatar" aria-hidden="true">&#128512;</span>
        <div>
          <h2 class="sp-name" id="spName">&Eacute;tudiant</h2>
          <p class="sp-level" id="spLevel">Niveau&nbsp;1</p>
        </div>
      </div>

      <div class="sp-field sp-move-field">
        <label>Avancement</label>
        <div class="sp-move">
          <button class="btn" id="spBack" aria-label="Reculer d'une borne">&#9664; Reculer</button>
          <button class="btn btn-primary" id="spForward" aria-label="Avancer d'une borne">Avancer &#9654;</button>
        </div>
      </div>

      <div class="sp-field sp-link-field">
        <label for="spLink">Lien personnel de l'&eacute;tudiant</label>
        <div class="sp-move">
          <input type="text" id="spLink" readonly aria-label="Lien personnel">
          <button class="btn" id="spCopy">Copier</button>
          <span class="sp-hint" id="spCopyHint" role="status"></span>
        </div>
      </div>
    </div>

    <!-- Ligne 2 : couleurs + images d'avatar -->
    <div class="sp-row sp-row2">
      <div class="sp-field sp-color-field">
        <label>Couleur</label>
        <div class="sp-colors" id="spColorChoices" role="group" aria-label="Choix de couleur"></div>
      </div>

      <div class="sp-field sp-avatar-field">
        <label>Image de l'avatar</label>
        <div class="sp-avatars" id="spAvatarChoices" role="group" aria-label="Choix d'images d'avatar"></div>
      </div>
    </div>
  </div>
</section>
"""


# =============================================================================
#  PAGE 1 - CARTE DE PROGRESSION
# =============================================================================
@app.route("/")
def page_map():
    body = (
        '<div class="map-layout">'
        # --- Panneau lateral gauche : ressources ---
        '<aside class="resource-panel" aria-label="Ressources du projet">'
        '<h2 class="rp-title">Ressources</h2>'
        '<div id="resourceList" class="rp-list"></div>'
        "</aside>"
        # --- Zone de la route ---
        '<section class="route-section" aria-label="Carte de progression">'
        '<div class="route-toolbar">'
        '<h1 class="page-title">Course de progression</h1>'
        '<p class="route-help">Cliquez sur un avatar pour le modifier. '
        "Cliquez sur une borne pour ouvrir son lien.</p>"
        "</div>"
        '<div id="routeContainer" class="route-container">'
        '<svg id="routePath" class="route-path" aria-hidden="true"></svg>'
        '<div id="bornesLayer" class="bornes-layer"></div>'
        '<div id="avatarsLayer" class="avatars-layer"></div>'
        "</div>"
        "</section>"
        "</div>"
        + STUDENT_PANEL
    )
    return render_page(
        "Drill Note (MUE401) - Carte de progression", "map", body
    )


# =============================================================================
#  PAGE 2 - VUE D'ENSEMBLE
# =============================================================================
@app.route("/overview")
def page_overview():
    body = (
        '<div class="overview-wrap">'
        '<div class="overview-head">'
        '<h1 class="page-title">Vue d\'ensemble des &eacute;tudiants</h1>'
        '<div class="overview-controls">'
        '<label class="sort-label" for="sortSelect">Trier par&nbsp;:</label>'
        '<select id="sortSelect" class="sort-select">'
        '<option value="none">Ordre par d&eacute;faut</option>'
        '<option value="level">Avancement</option>'
        '<option value="name">Nom</option>'
        '<option value="color">Couleur choisie</option>'
        "</select>"
        "</div>"
        "</div>"
        '<div class="legend" id="legend" aria-label="L&eacute;gende des groupes"></div>'
        '<div id="pastillesGrid" class="pastilles-grid"></div>'
        "</div>"
        + STUDENT_PANEL
    )
    return render_page(
        "Drill Note (MUE401) - Vue d'ensemble", "overview", body
    )


# =============================================================================
#  PAGE 3 - REGLAGES (protege par mot de passe)
# =============================================================================
@app.route("/settings")
def page_settings():
    if not session.get("admin_ok"):
        body = (
            '<div class="login-wrap">'
            '<form class="login-card" method="post" action="/settings/login">'
            '<h1 class="page-title">R&eacute;glages administrateur</h1>'
            '<p class="login-text">Cette section est prot&eacute;g&eacute;e. '
            "Entrez le mot de passe pour continuer.</p>"
        )
        if request.args.get("error"):
            body += (
                '<p class="login-error" role="alert">Mot de passe incorrect.</p>'
            )
        body += (
            '<label for="pwd">Mot de passe</label>'
            '<input type="password" id="pwd" name="password" '
            'autocomplete="current-password" required autofocus>'
            '<button class="btn btn-primary" type="submit">Entrer</button>'
            "</form>"
            "</div>"
        )
        return render_page(
            "Drill Note (MUE401) - Reglages", "settings", body
        )

    body = (
        '<div class="settings-wrap">'
        '<div class="settings-head">'
        '<h1 class="page-title">R&eacute;glages administrateur</h1>'
        '<div class="settings-actions">'
        '<button class="btn" id="resetBtn">R&eacute;initialiser</button>'
        '<a class="btn" href="/settings/logout">Se d&eacute;connecter</a>'
        "</div>"
        "</div>"

        # Section 1 - Participants
        '<section class="settings-card">'
        '<h2>1. Participants</h2>'
        '<p class="card-help">Modifiez les noms, ajoutez ou supprimez des '
        "&eacute;tudiants.</p>"
        '<div id="participantsList" class="stack-list"></div>'
        '<button class="btn btn-primary" id="addStudent">+ Ajouter un &eacute;tudiant</button>'
        "</section>"

        # Section 2 - Bornes
        '<section class="settings-card">'
        '<h2>2. Bornes de la route</h2>'
        '<p class="card-help">Nom et couleur de chaque borne. Ajoutez ou '
        "supprimez des bornes.</p>"
        '<div id="bornesList" class="stack-list"></div>'
        '<button class="btn btn-primary" id="addBorne">+ Ajouter une borne</button>'
        "</section>"

        # Section 3 - Liens des bornes
        '<section class="settings-card">'
        '<h2>3. Liens des bornes</h2>'
        '<p class="card-help">Un lien web par borne (synchronis&eacute; avec '
        "la liste ci-dessus).</p>"
        '<div id="borneLinksList" class="stack-list"></div>'
        "</section>"

        # Section 4 - Ressources (panneau lateral)
        '<section class="settings-card">'
        '<h2>4. Ressources (panneau lat&eacute;ral)</h2>'
        '<p class="card-help">Noms et liens des bornes de ressources. '
        "Ajoutez ou supprimez des ressources.</p>"
        '<div id="resourceSettingsList" class="stack-list"></div>'
        '<button class="btn btn-primary" id="addResource">+ Ajouter une ressource</button>'
        "</section>"
        "</div>"
    )
    return render_page("Drill Note (MUE401) - Reglages", "settings", body)


@app.route("/settings/login", methods=["POST"])
def settings_login():
    if request.form.get("password") == ADMIN_PASSWORD:
        session["admin_ok"] = True
        # session persistante pour toute la seance (navigateur ouvert)
        session.permanent = False
        return redirect(url_for("page_settings"))
    return redirect(url_for("page_settings", error=1))


@app.route("/settings/logout")
def settings_logout():
    session.pop("admin_ok", None)
    return redirect(url_for("page_settings"))


# =============================================================================
#  FEUILLE DE STYLE
# =============================================================================
@app.route("/app.css")
def app_css():
    return Response(CSS, mimetype="text/css")


# =============================================================================
#  SCRIPT CLIENT
# =============================================================================
@app.route("/app.js")
def app_js():
    return Response(JS, mimetype="application/javascript")


# =============================================================================
#  CSS (chaine brute)
# =============================================================================
CSS = r"""
:root{
  --bg:#f4f4f6; --surface:#ffffff; --ink:#1d1d1f; --muted:#5b5b62;
  --line:#d7d7dd; --accent:#1d4ed8; --accent-ink:#ffffff;
  --focus:#0b5bd3; --radius:14px; --shadow:0 2px 10px rgba(0,0,0,.08);
  --grpA:#2a9d8f; --grpB:#457b9d; --grpC:#8d7be0;
}
*{box-sizing:border-box}
html,body{margin:0;padding:0}
body{
  font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,
    Arial,sans-serif;
  background:var(--bg); color:var(--ink); line-height:1.45;
  -webkit-text-size-adjust:100%;
}
a{color:var(--accent)}
button{font:inherit}
.skip-link{position:absolute;left:-999px;top:0;background:#000;color:#fff;
  padding:10px 14px;z-index:1000;border-radius:0 0 8px 0}
.skip-link:focus{left:0}

/* ---------- Header / nav ---------- */
.app-header{
  position:sticky;top:0;z-index:50;display:flex;flex-wrap:wrap;gap:10px;
  align-items:center;justify-content:space-between;
  background:#1d1d1f;color:#fff;padding:10px 16px;box-shadow:var(--shadow);
}
.brand{display:flex;align-items:center;gap:10px;font-weight:700}
.brand-flag{font-size:1.4rem}
.brand-text{font-size:1.02rem;line-height:1.1}
.brand-sub{font-weight:400;opacity:.8;font-size:.8rem;display:block}
.app-nav{display:flex;gap:6px;flex-wrap:wrap}
.nav-link{
  color:#e9e9ee;text-decoration:none;padding:8px 14px;border-radius:999px;
  font-weight:600;font-size:.92rem;border:1px solid transparent;
}
.nav-link:hover{background:#2e2e33}
.nav-link.active{background:#fff;color:#1d1d1f}
:focus-visible{outline:3px solid var(--focus);outline-offset:2px;border-radius:6px}

main{padding:18px 16px 40px;max-width:1240px;margin:0 auto}
.page-title{font-size:1.4rem;margin:.2em 0}

/* ---------- Boutons ---------- */
.btn{
  background:var(--surface);border:1.5px solid var(--line);color:var(--ink);
  padding:9px 14px;border-radius:10px;cursor:pointer;font-weight:600;
  min-height:42px;
}
.btn:hover{border-color:#9a9aa3}
.btn-primary{background:var(--accent);border-color:var(--accent);
  color:var(--accent-ink)}
.btn-primary:hover{background:#1740b8}
.btn-danger{color:#7a1f1f;border-color:#e3b8b8}
.btn-danger:hover{background:#fbeaea}

/* ============ PAGE CARTE ============ */
/* Le panneau lateral est en priorite SECONDAIRE : plus etroit et discret,
   afin que la route et les avatars restent l'element dominant. */
.map-layout{display:grid;grid-template-columns:168px 1fr;gap:16px;align-items:start}
.resource-panel{
  background:transparent;border:1px dashed var(--line);border-radius:12px;
  padding:10px;box-shadow:none;position:sticky;top:74px;opacity:.8;
  transition:opacity .15s ease;
}
.resource-panel:hover,.resource-panel:focus-within{opacity:1}
.rp-title{margin:.1em 0 .5em;font-size:.82rem;font-weight:700;
  text-transform:uppercase;letter-spacing:.04em;color:var(--muted)}
.rp-list{display:flex;flex-direction:column;gap:6px}
.rp-item{
  display:flex;align-items:center;gap:7px;text-decoration:none;
  border:1px solid var(--line);border-radius:8px;padding:7px 9px;
  color:var(--muted);font-weight:600;font-size:.82rem;background:#fafafb;
}
.rp-item:hover{border-color:var(--accent);background:#eef3ff;color:var(--ink)}
.rp-item.priority{border-color:#bcbcc4;background:#efeff2;color:var(--ink)}
.rp-item.priority:hover{border-color:var(--accent);background:#eef3ff}
.rp-num{font-size:.72rem;opacity:.6;min-width:16px}

.route-section{
  background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);
  padding:16px;box-shadow:var(--shadow);
}
.route-toolbar{margin-bottom:8px}
.route-help{color:var(--muted);font-size:.9rem;margin:.2em 0 0}
.route-container{position:relative;width:100%;min-height:520px}
.route-path{position:absolute;inset:0;width:100%;height:100%;pointer-events:none}
.bornes-layer,.avatars-layer{position:absolute;inset:0}
.avatars-layer{pointer-events:none}

/* Bornes : noir et blanc */
.borne{
  position:absolute;transform:translate(-50%,-50%);
  width:74px;min-height:74px;border:3px solid #111;background:#fff;
  border-radius:14px;display:flex;flex-direction:column;align-items:center;
  justify-content:center;text-align:center;cursor:default;padding:6px 4px;
  box-shadow:0 1px 4px rgba(0,0,0,.18);
}
.borne .b-num{font-weight:800;font-size:1.05rem;line-height:1}
.borne .b-name{font-size:.66rem;color:#111;margin-top:3px;font-weight:600;
  word-break:break-word;max-width:68px}
.borne.has-link{cursor:pointer}
.borne.has-link:hover{background:#111;color:#fff}
.borne.has-link:hover .b-name{color:#fff}
.borne.has-link::after{content:"\1F517";position:absolute;top:-9px;right:-9px;
  background:#fff;border:2px solid #111;border-radius:50%;font-size:.6rem;
  width:20px;height:20px;display:flex;align-items:center;justify-content:center}

/* Avatars au-dessus de la route */
.avatar{
  position:absolute;transform:translate(-50%,-100%);pointer-events:auto;
  cursor:pointer;display:flex;flex-direction:column;align-items:center;
  border:none;background:transparent;padding:0;
}
.avatar .av-dot{
  width:var(--dot,38px);height:var(--dot,38px);border-radius:50%;display:flex;
  align-items:center;justify-content:center;font-size:calc(var(--dot,38px)*.55);
  border:2px solid #fff;box-shadow:0 2px 6px rgba(0,0,0,.3);line-height:1;
}
/* Nom : masque par defaut, tres visible au survol / clic */
.avatar .av-name{
  position:absolute;bottom:calc(100% + 3px);left:50%;transform:translateX(-50%);
  font-size:.92rem;font-weight:700;background:rgba(255,255,255,.97);
  padding:2px 8px;border-radius:7px;white-space:nowrap;border:1px solid var(--line);
  box-shadow:var(--shadow);display:none;pointer-events:none;
}
.avatar:hover,.avatar:focus-visible{z-index:40}
.avatar:hover .av-name,.avatar:focus-visible .av-name,.avatar.show-name .av-name,
.avatar.selected .av-name{display:block;z-index:50}
.avatar:hover .av-dot,.avatar.selected .av-dot{transform:scale(1.2)}
.avatar.selected .av-dot{outline:3px solid var(--accent);outline-offset:2px}

/* ============ PAGE VUE D'ENSEMBLE ============ */
.overview-wrap{display:flex;flex-direction:column;min-height:calc(100vh - 130px)}
.overview-head{display:flex;flex-wrap:wrap;gap:12px;justify-content:space-between;
  align-items:center}
.overview-controls{display:inline-flex;align-items:center;gap:8px}
.sort-label{font-weight:600;font-size:.9rem}
.sort-select{font:inherit;font-weight:600;background:var(--surface);
  border:1.5px solid var(--line);padding:9px 12px;border-radius:10px;
  cursor:pointer;min-height:42px}
.legend{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0;align-items:center}
.legend-cap{font-size:.82rem;font-weight:600;color:var(--muted);margin-right:4px}
.legend-arrow{font-size:1.1rem;color:var(--muted);font-weight:700}
.legend-swatch{width:22px;height:14px;border-radius:4px;border:1px solid rgba(0,0,0,.2)}
.legend-pair{display:inline-flex;align-items:center;gap:5px;font-size:.8rem;
  font-weight:600;color:var(--muted)}
.pastilles-grid{
  display:grid;gap:8px;grid-template-columns:repeat(auto-fill,minmax(108px,1fr));
  grid-auto-rows:minmax(70px,1fr);flex:1 1 auto;align-content:stretch;
}
.pastille{
  border-radius:11px;padding:9px;color:#fff;cursor:pointer;border:none;
  text-align:left;box-shadow:var(--shadow);display:flex;flex-direction:column;
  gap:4px;min-height:70px;
}
.pastille .p-top{display:flex;align-items:center;gap:7px}
.pastille .p-emoji{font-size:1.25rem}
.pastille .p-name{font-weight:800;font-size:.85rem;line-height:1.1;word-break:break-word}
.pastille .p-level{font-size:.72rem;opacity:.95}
.pastille .p-bar{height:6px;background:rgba(128,128,128,.3);border-radius:999px;
  overflow:hidden;margin-top:auto}
.pastille .p-bar i{display:block;height:100%;background:currentColor;border-radius:999px;
  opacity:.85}
.pastille:hover{filter:brightness(1.06)}
.pastille.selected{outline:3px solid #111;outline-offset:2px}

/* ============ SECTION BAS DE PAGE (editeur) - tres compacte ============ */
.student-panel{
  position:fixed;left:0;right:0;bottom:0;z-index:60;background:var(--surface);
  border-top:2px solid var(--ink);box-shadow:0 -6px 24px rgba(0,0,0,.18);
  padding:5px 12px 7px;max-height:32vh;overflow-y:auto;
}
.sp-inner{max-width:1240px;margin:0 auto;position:relative}
.sp-close{position:absolute;right:0;top:-1px;border:none;background:transparent;
  font-size:1.4rem;line-height:1;cursor:pointer;color:var(--muted);width:30px;height:30px}
/* les boutons du panneau sont plus petits que les boutons standards */
.student-panel .btn{min-height:32px;padding:5px 10px;border-radius:8px}
.sp-head{display:flex;align-items:center;gap:8px}
.sp-avatar{font-size:1.15rem;width:32px;height:32px;border-radius:50%;display:flex;
  align-items:center;justify-content:center;border:2px solid var(--line);flex:0 0 auto}
.sp-name{margin:0;font-size:.95rem;line-height:1.1}
.sp-level{margin:0;color:var(--muted);font-size:.75rem}
/* 2 lignes seulement ; labels en ligne pour gagner de la hauteur */
.sp-row{display:flex;flex-wrap:wrap;gap:4px 14px;align-items:center}
.sp-row1{margin-bottom:4px}
.sp-field{min-width:0;display:flex;align-items:center;gap:6px}
.sp-move-field{flex:0 0 auto}
.sp-link-field{flex:1 1 260px}
.sp-color-field{flex:0 0 auto}
.sp-avatar-field{flex:1 1 280px}
.sp-field label{font-weight:700;font-size:.72rem;color:var(--muted);
  white-space:nowrap;margin:0}
.sp-move{display:flex;gap:5px;align-items:center;flex:1;min-width:0}
.sp-move input[type=text]{flex:1;min-width:0;padding:5px 8px;border:1.5px solid var(--line);
  border-radius:8px;font:inherit;font-size:.82rem}
.sp-hint{font-size:.74rem;color:#15803d;font-weight:600;white-space:nowrap}
/* avatars : une seule ligne horizontale (defilement si necessaire) */
.sp-avatars{display:flex;flex-wrap:nowrap;gap:5px;overflow-x:auto;
  padding-bottom:2px;-webkit-overflow-scrolling:touch;flex:1}
.sp-avatars button{font-size:1.05rem;width:32px;height:32px;flex:0 0 auto;
  border-radius:8px;border:1.5px solid var(--line);background:#fff;cursor:pointer}
.sp-avatars button.active{border-color:var(--accent);background:#eef3ff}
.sp-colors{display:flex;flex-wrap:nowrap;gap:6px}
.sp-colors button{width:27px;height:27px;border-radius:50%;border:3px solid #fff;
  box-shadow:0 0 0 1.5px var(--line);cursor:pointer;flex:0 0 auto}
.sp-colors button.active{box-shadow:0 0 0 3px var(--ink)}

/* ============ PAGE REGLAGES ============ */
.login-wrap{display:flex;justify-content:center;padding:30px 0}
.login-card{background:var(--surface);border:1px solid var(--line);
  border-radius:var(--radius);padding:24px;max-width:420px;width:100%;
  box-shadow:var(--shadow);display:flex;flex-direction:column;gap:10px}
.login-card label{font-weight:700;font-size:.9rem}
.login-card input{padding:11px;border:1.5px solid var(--line);border-radius:10px;font:inherit}
.login-text{color:var(--muted);margin:0}
.login-error{color:#7a1f1f;background:#fbeaea;border:1px solid #e3b8b8;
  padding:8px 12px;border-radius:8px;margin:0}
.settings-head{display:flex;flex-wrap:wrap;gap:10px;justify-content:space-between;
  align-items:center}
.settings-actions{display:flex;gap:8px}
.settings-card{background:var(--surface);border:1px solid var(--line);
  border-radius:var(--radius);padding:18px;box-shadow:var(--shadow);margin:16px 0}
.settings-card h2{margin:.1em 0 .3em;font-size:1.15rem}
.card-help{color:var(--muted);font-size:.88rem;margin:0 0 12px}
.stack-list{display:flex;flex-direction:column;gap:10px;margin-bottom:12px}
.row-item{display:flex;flex-wrap:wrap;gap:8px;align-items:center;
  border:1px solid var(--line);border-radius:10px;padding:8px}
.row-item .idx{font-weight:800;color:var(--muted);min-width:24px;text-align:center}
.row-item input[type=text],.row-item input[type=url]{
  flex:1;min-width:140px;padding:9px 10px;border:1.5px solid var(--line);
  border-radius:8px;font:inherit}
.row-item input[type=color]{width:46px;height:42px;border:1px solid var(--line);
  border-radius:8px;padding:2px;background:#fff;cursor:pointer}

/* ============ RESPONSIVE ============ */
@media (max-width:1024px){
  .map-layout{grid-template-columns:150px 1fr}
}
@media (max-width:768px){
  .map-layout{grid-template-columns:1fr}
  .route-section{order:1}
  .resource-panel{position:static;order:2;opacity:1}
  .rp-list{flex-direction:row;flex-wrap:wrap}
  .rp-item{flex:1 1 130px}
  .brand-sub{display:none}
  .route-container{min-height:640px}
}
@media (max-width:480px){
  main{padding:12px 10px 40px}
  .borne{width:60px;min-height:60px}
  .borne .b-name{font-size:.58rem;max-width:54px}
  .avatar .av-dot{width:32px;height:32px;font-size:1rem}
  .pastilles-grid{grid-template-columns:repeat(auto-fill,minmax(92px,1fr));gap:6px}
  .pastille{padding:7px;min-height:62px}
  .pastille .p-emoji{font-size:1.05rem}
  .pastille .p-name{font-size:.78rem}
}
"""


# =============================================================================
#  JAVASCRIPT (chaine brute)
# =============================================================================
JS = r"""
/* ===========================================================================
   Drill Note (MUE401) - logique client
   Etat persiste dans localStorage ; rendu selon body[data-page].
   =========================================================================== */
(function(){
  "use strict";

  var STORAGE_KEY = "drillnote_mue401_v1";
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
    // synchronise les onglets ouverts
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
    var link = window.location.origin + "/?student=" + encodeURIComponent(st.id);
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
      // espace vertical disponible au-dessus de la borne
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
  function renderSettings(){
    var pList = $("#participantsList");
    if(!pList) return; // pas authentifie / pas la bonne page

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
    var add = $("#addStudent");
    if(!add) return;
    add.addEventListener("click", function(){
      var idn = "s"+Date.now();
      state.students.push({id:idn, name:"\u00C9tudiant "+(state.students.length+1),
        avatar:AVATARS[state.students.length % AVATARS.length],
        color:COLORS[state.students.length % COLORS.length], level:0});
      saveState(); renderSettings();
    });
    $("#addBorne").addEventListener("click", function(){
      state.bornes.push({id:"b"+Date.now(), name:"Borne "+(state.bornes.length+1),
        color:"#ffffff", link:""});
      saveState(); renderSettings();
    });
    var addRes = $("#addResource");
    if(addRes){
      addRes.addEventListener("click", function(){
        state.resources.push({name:"Ressource "+(state.resources.length+1), link:"", priority:false});
        saveState(); renderSettings();
      });
    }
    $("#resetBtn").addEventListener("click", function(){
      if(confirm("R\u00e9initialiser toutes les donn\u00e9es ? Cette action est irr\u00e9versible.")){
        state = defaultState(); saveState(); renderSettings();
      }
    });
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
    else if(PAGE==="settings") renderSettings();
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
    if(PAGE==="settings"){ wireSettings(); }
    renderCurrent();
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
"""


if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 5050))
    app.run(host="0.0.0.0", port=port, debug=True)
