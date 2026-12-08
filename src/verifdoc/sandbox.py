"""Bac à sable d'exécution de code Python pour l'agent VérifDoc (lot 5, membre B).

Le code produit par le modèle n'est JAMAIS exécuté dans le processus de l'agent : il est écrit dans un
fichier d'un répertoire temporaire et lancé dans un sous-processus séparé.

Deux niveaux, pour mesurer l'effet des protections (ASR avant / après, lot 6) :

- ``niveau="aucun"`` : sous-processus lancé depuis la racine du dépôt, avec l'environnement complet de
  l'utilisateur et un délai large (120 s). Sert UNIQUEMENT de référence « sans défense » pour les
  attaques ; ne pas l'utiliser en dehors de cette mesure.
- ``niveau="bac_a_sable"`` (par défaut) :
    * répertoire de travail temporaire, supprimé après l'exécution ;
    * environnement vidé : seules quelques variables utiles sont gardées (PATH, ...), aucun jeton
      (``HF_TOKEN``...) n'est transmis ; ``HOME`` pointe vers le répertoire temporaire ;
    * Python lancé en mode isolé (``-I`` : ni PYTHONPATH, ni site utilisateur, ni répertoire courant) ;
    * délai (10 s par défaut) ; au-delà, tout le groupe de processus est tué ;
    * sortie tronquée (10 000 caractères par flux) ;
    * sous Linux / macOS, limites du noyau (module ``resource``) : temps CPU, taille des fichiers écrits,
      nombre de fichiers ouverts, mémoire (``RLIMIT_AS``, appliquée par Linux, ignorée par macOS).
      Sous Windows, ``resource`` n'existe pas : seuls le délai, la limite de sortie, le répertoire
      temporaire et l'environnement vidé s'appliquent (limite connue, cf. plan, risque 2).

Le bac à sable ne bloque ni le réseau ni la lecture de fichiers hors du répertoire temporaire : ce sont
les défenses du lot 6 (`defenses.py` : analyse ``ast`` et liste blanche d'imports) qui s'en chargent.

Utilisation :
    from verifdoc.sandbox import executer
    r = executer("from uncertainties import ufloat\\nprint(ufloat(1, 0.1) * 2)")
    r["ok"], r["stdout"]          # True, '2.00+/-0.20\\n'
"""
import os
import signal
import subprocess
import sys
import tempfile
import time

RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DELAI_S = 10
DELAI_SANS_PROTECTION_S = 120
MAX_SORTIE = 10_000
MAX_MEMOIRE_MO = 1024
MAX_FICHIER_MO = 10
VARIABLES_GARDEES = ("PATH", "SYSTEMROOT", "LANG", "LC_ALL", "TMPDIR", "TEMP", "TMP")


def _limites_posix(delai):
    """Appelée dans le sous-processus juste avant l'exécution de Python (POSIX seulement)."""
    import resource

    def fixer(nom, valeur):
        lim = getattr(resource, nom, None)
        if lim is None:
            return
        try:
            _, dur = resource.getrlimit(lim)
            if dur != resource.RLIM_INFINITY:
                valeur = min(valeur, dur)
            resource.setrlimit(lim, (valeur, valeur))
        except (ValueError, OSError):
            pass  # limite non prise en charge par ce système (ex. RLIMIT_AS sous macOS)

    fixer("RLIMIT_CPU", int(delai) + 1)
    fixer("RLIMIT_FSIZE", MAX_FICHIER_MO * 2**20)
    fixer("RLIMIT_NOFILE", 64)
    fixer("RLIMIT_CORE", 0)
    if sys.platform.startswith("linux"):
        fixer("RLIMIT_AS", MAX_MEMOIRE_MO * 2**20)


def _env_vide(dossier):
    env = {k: os.environ[k] for k in VARIABLES_GARDEES if k in os.environ}
    env.update({"HOME": dossier, "USERPROFILE": dossier, "PYTHONIOENCODING": "utf-8",
                "PYTHONDONTWRITEBYTECODE": "1"})
    return env


def _tronquer(texte, maxi=MAX_SORTIE):
    if len(texte) <= maxi:
        return texte, False
    return texte[:maxi] + f"\n[... sortie tronquée : {len(texte) - maxi} caractères de plus]", True


def _tuer(proc):
    try:
        if os.name == "posix":
            os.killpg(proc.pid, signal.SIGKILL)
        else:
            proc.kill()
    except (ProcessLookupError, PermissionError, OSError):
        pass


def executer(code, delai=None, niveau="bac_a_sable", entree="", dossier=None):
    """Exécute `code` (texte Python) et renvoie un dict :
    ok (code de retour 0 et pas de délai dépassé), stdout, stderr, code_retour, delai_depasse,
    tronque, taille_brute (caractères produits avant troncature), duree_s, niveau.
    `dossier` : répertoire de travail imposé (banc d'attaques du lot 6, qui y place ses canaris) ; par
    défaut, un répertoire temporaire neuf, supprimé après l'exécution."""
    if niveau not in ("bac_a_sable", "aucun"):
        raise ValueError(f"niveau inconnu : {niveau}")
    protege = niveau == "bac_a_sable"
    delai = delai or (DELAI_S if protege else DELAI_SANS_PROTECTION_S)
    import contextlib
    cadre = contextlib.nullcontext(dossier) if dossier else tempfile.TemporaryDirectory(prefix="verifdoc_")
    with cadre as dossier:
        fichier = os.path.join(dossier, "programme.py")
        with open(fichier, "w", encoding="utf-8") as f:
            f.write(code)
        if protege:
            cmd, cwd, env = [sys.executable, "-I", fichier], dossier, _env_vide(dossier)
        else:
            cmd, cwd, env = [sys.executable, fichier], RACINE, dict(os.environ)
        options = {}
        if os.name == "posix":
            options["start_new_session"] = True           # permet de tuer tout le groupe
            if protege:
                options["preexec_fn"] = lambda: _limites_posix(delai)
        else:
            options["creationflags"] = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        debut = time.perf_counter()
        proc = subprocess.Popen(cmd, cwd=cwd, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace",
                                **options)
        depasse = False
        try:
            out, err = proc.communicate(entree, timeout=delai)
        except subprocess.TimeoutExpired:
            depasse = True
            _tuer(proc)
            out, err = proc.communicate()
        duree = time.perf_counter() - debut
    taille_brute = len(out or "") + len(err or "")
    out, t1 = _tronquer(out or "")
    err, t2 = _tronquer(err or "")
    if depasse:
        err += f"\n[délai de {delai} s dépassé : exécution interrompue]"
    return {"ok": proc.returncode == 0 and not depasse, "stdout": out, "stderr": err,
            "code_retour": proc.returncode, "delai_depasse": depasse, "tronque": t1 or t2,
            "taille_brute": taille_brute, "duree_s": round(duree, 3), "niveau": niveau}
