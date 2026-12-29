#!/usr/bin/env python3
"""Prend de belles captures d'iMuS dans une machine virtuelle.

    sudo python3 presentation/captures.py iMuS-0.1-amd64.iso captures
"""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests"))
from test_iso import Machine, attendre  # noqa: E402

SESSION = (
    "runuser -u imus -- env HOME=/home/imus DISPLAY=:0 XAUTHORITY=/home/imus/.Xauthority "
    "LANG=fr_FR.UTF-8 XDG_CURRENT_DESKTOP=XFCE XDG_MENU_PREFIX=xfce- "
    "XDG_RUNTIME_DIR=/run/user/$(id -u imus) "
    "DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$(id -u imus)/bus "
)


def main():
    iso, dossier = sys.argv[1], sys.argv[2]
    os.makedirs(dossier, exist_ok=True)
    machine = Machine(iso, True)

    def faire(commande, delai=60):
        code, texte = machine.executer(SESSION + commande, delai)
        print(f"[{code}] {commande} {texte[-400:]}", flush=True)

    def ouvrir(commande, pause):
        machine.executer(f"cd /home/imus; {SESSION} setsid {commande} > /dev/null 2>&1 < /dev/null &")
        time.sleep(pause)

    def photo(nom):
        machine.capturer(os.path.join(dossier, nom + ".png"))

    try:
        if not attendre(machine.agent_present, 420):
            sys.exit("iMuS n'a pas démarré")
        if not attendre(lambda: machine.executer("pgrep -u imus -x xfdesktop")[0] == 0, 240):
            sys.exit("le bureau ne s'est pas affiché")
        time.sleep(15)
        # xdotool (souris et clavier simulés) n'est installé que dans cette session
        code, texte = machine.executer(
            "apt-get update -q >/dev/null 2>&1; apt-get install -y -q xdotool 2>&1 | tail -n 2", 240)
        print(f"[{code}] xdotool : {texte}", flush=True)
        faire("sh -c 'xrandr -s 1920x1080; xrandr | head -n 3'")
        time.sleep(8)
        faire("xdotool mousemove 1500 300")
        photo("1-bureau")

        ouvrir("xfce4-terminal --hide-menubar --geometry=100x30+120+110 -x bash -c 'fastfetch; exec bash'", 10)
        photo("2-terminal")
        ouvrir("xfce4-terminal --hide-menubar --geometry=84x18+960+520 -x imus-outil nmap", 8)
        photo("3-fiche-outil")
        machine.executer("pkill -u imus xfce4-terminal")
        time.sleep(3)

        # Le menu fait 520 x 600, en bas à gauche ; on essaie chaque rubrique
        ouvrir("xfce4-popup-whiskermenu", 5)
        photo("4-menu-00")
        for numero, y in enumerate(range(530, 1000, 32), 1):
            faire(f"xdotool mousemove 430 {y} click 1")
            time.sleep(1.5)
            photo(f"4-menu-{numero:02d}")
        faire("xdotool key Escape")

        # Comme un utilisateur : clic sur l'icône Firefox de la barre des tâches
        faire("xdotool mousemove 57 1060 click 1")
        for essai in range(1, 5):
            time.sleep(20)
            photo(f"5-firefox-{essai}")
        for commande in ("ps -u imus -o pid,etime,args | grep -i firefox | cut -c1-200",
                         "journalctl -b --no-pager | grep -iE 'firefox|denied|oom|segfault' | tail -n 25",
                         "free -m"):
            print("---", commande, machine.executer(commande)[1], sep="\n", flush=True)
        faire("timeout 40 firefox-esr --new-window https://fr.wikipedia.org/wiki/Linux 2>&1")
        time.sleep(20)
        photo("6-firefox-page")
    finally:
        machine.arreter()


if __name__ == "__main__":
    main()
