#!/usr/bin/env python3
"""Démarre l'ISO d'iMuS dans une machine virtuelle et vérifie qu'elle marche.

    sudo python3 tests/test_iso.py sortie/iMuS-0.1-amd64.iso --captures captures

L'ISO est branchée comme une clé USB, deux fois : en UEFI avec Secure Boot (PC
récent), puis en BIOS (ancien PC). Des captures d'écran sont enregistrées.
Le test n'installe pas iMuS sur un disque : cela reste à essayer à la main.
"""
import argparse
import base64
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time

OVMF_CODE = "/usr/share/OVMF/OVMF_CODE_4M.secboot.fd"
OVMF_VARS = "/usr/share/OVMF/OVMF_VARS_4M.ms.fd"
SECUREBOOT = "/sys/firmware/efi/efivars/SecureBoot-8be4df61-93ca-11d2-aa0d-00e098032b8c"
POOL = "/run/live/medium/pool"

# (description, commande exécutée en root dans iMuS ; 0 = réussi)
CONTROLES = [
    ("le système s'appelle iMuS", '. /etc/os-release && test "$NAME" = iMuS'),
    ("la barre des tâches est lancée", "pgrep -u imus -x xfce4-panel"),
    ("le réseau est géré par NetworkManager", "systemctl is-active NetworkManager"),
    ("le pare-feu est actif", "LC_ALL=C ufw status | grep -q '^Status: active'"),
    ("Tor est éteint par défaut", "! systemctl is-active tor.service"),
    ("tous les outils du menu sont installés", "test ! -s /usr/share/imus/outils-manquants.txt"),
    ("Firefox est installé", "command -v firefox-esr"),
    ("l'icône d'installation est sur le bureau",
     "ls /home/imus/*/calamares-install-debian.desktop"),
    ("GRUB BIOS est dans l'ISO (installation sans Internet)",
     f"find {POOL} -name 'grub-pc_*.deb' | grep -q ."),
    ("GRUB UEFI est dans l'ISO (installation sans Internet)",
     f"find {POOL} -name 'grub-efi-amd64_*.deb' | grep -q ."),
]

# Sécurité. IMAGE est le système tel qu'il sera copié sur le disque.
IMAGE = "/run/live/rootfs/filesystem.squashfs"
SECURITE = [
    ("aucun service n'écoute le réseau",
     "! ss -H -tulnp | grep -vE '(127\\.[0-9.]+|\\[::1\\])(%[a-z0-9]+)?:[0-9]+ ' | grep -vE ':(68|546) '"),
    ("cups-browsed et avahi sont éteints",
     "! systemctl is-active cups-browsed.service avahi-daemon.service avahi-daemon.socket"),
    ("le noyau est durci",
     "test \"$(sysctl -n kernel.yama.ptrace_scope kernel.kptr_restrict kernel.dmesg_restrict "
     "kernel.kexec_load_disabled net.ipv4.conf.all.accept_redirects | tr -d '\\n')\" = 11110"),
    ("AppArmor est actif", "aa-status --enabled"),
    ("les mises à jour automatiques sont réglées",
     "apt-config dump | grep -q '^APT::Periodic::Unattended-Upgrade \"1\"' && "
     "systemctl is-enabled apt-daily.timer apt-daily-upgrade.timer"),
    ("elles visent les correctifs de sécurité Debian",
     # LC_ALL=C : sans cela, les messages sont en français
     "{ LC_ALL=C unattended-upgrade --dry-run --debug > /tmp/uu.log 2>&1 && "
     "grep 'Allowed origins' /tmp/uu.log | grep -q 'codename=trixie-security'; } || "
     "{ tail -n 15 /tmp/uu.log; false; }"),
    ("elles sont en pause dans la session live",
     "! systemctl is-active apt-daily.timer apt-daily-upgrade.timer"),
    ("aucun compte ni mot de passe n'est livré dans l'image",
     f"test -s {IMAGE}/etc/shadow && ! awk -F: '$2 !~ /^[!*]/' {IMAGE}/etc/shadow | grep . && "
     f"! awk -F: '$3 >= 1000 && $3 < 60000' {IMAGE}/etc/passwd | grep ."),
    ("aucune clé privée n'est livrée dans l'image",
     f"test -d {IMAGE}/etc && ! find {IMAGE}/etc/ssh {IMAGE}/etc/ssl/private {IMAGE}/var/lib/tor "
     "-type f \\( -name '*_key' -o -name '*.key' \\) 2>/dev/null | grep ."),
    ("sudo demandera un mot de passe une fois installé",
     f"test -d {IMAGE}/etc/sudoers.d && ! grep -rs NOPASSWD {IMAGE}/etc/sudoers {IMAGE}/etc/sudoers.d"),
    ("l'installateur exige 8 caractères", "grep -q '^ *minLength: 8$' /etc/calamares/modules/users.conf"),
    ("l'étape finale de l'installation fonctionne",
     "/usr/lib/imus/apres-installation > /tmp/apres.log 2>&1; "
     "! command -v calamares && apt-get update 2>&1 | tee /tmp/maj.log | tail -n 5 && "
     "! grep -E '^(E|W|Err)' /tmp/maj.log && apt-cache policy | grep -q 'trixie-security/non-free-firmware'"),
]


class Machine:
    """Une machine virtuelle QEMU démarrée sur l'ISO."""

    def __init__(self, iso, uefi):
        self.dossier = tempfile.mkdtemp(prefix="imus-test-")
        self.numero = 0
        qga, qmp = self.chemin("qga"), self.chemin("qmp")
        commande = [
            "qemu-system-x86_64", "-enable-kvm", "-cpu", "host", "-smp", "4", "-m", "4096",
            "-machine", "q35,smm=on" if uefi else "q35",
            "-display", "none", "-vga", "std",
            "-drive", f"if=none,id=cle,format=raw,readonly=on,file={iso}",
            "-device", "qemu-xhci", "-device", "usb-storage,drive=cle,bootindex=1",
            "-nic", "user,model=virtio-net-pci",
            "-device", "virtio-serial",
            "-chardev", f"socket,path={qga},server=on,wait=off,id=qga0",
            "-device", "virtserialport,chardev=qga0,name=org.qemu.guest_agent.0",
            "-qmp", f"unix:{qmp},server=on,wait=off",
        ]
        if uefi:
            variables = self.chemin("vars.fd")
            shutil.copy(OVMF_VARS, variables)
            commande += [
                "-global", "driver=cfi.pflash01,property=secure,value=on",
                "-drive", f"if=pflash,format=raw,unit=0,readonly=on,file={OVMF_CODE}",
                "-drive", f"if=pflash,format=raw,unit=1,file={variables}",
            ]
        self.processus = subprocess.Popen(commande)
        self.qmp = self.connecter(qmp)
        self.lire(self.qmp, 10)
        self.demander_qmp("qmp_capabilities")
        self.qga = self.connecter(qga)

    def chemin(self, nom):
        return os.path.join(self.dossier, nom)

    def connecter(self, chemin):
        for _ in range(50):
            if self.processus.poll() is not None:
                sys.exit(f"QEMU s'est arrêté (code {self.processus.returncode})")
            try:
                prise = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                prise.connect(chemin)
                return {"prise": prise, "tampon": b""}
            except OSError:
                prise.close()
                time.sleep(0.2)
        sys.exit("QEMU ne répond pas")

    @staticmethod
    def lire(canal, delai):
        """Lit une ligne JSON, ou renvoie None si rien n'arrive à temps."""
        fin = time.monotonic() + delai
        while b"\n" not in canal["tampon"]:
            reste = fin - time.monotonic()
            if reste <= 0:
                return None
            canal["prise"].settimeout(reste)
            try:
                morceau = canal["prise"].recv(65536)
            except socket.timeout:
                return None
            if not morceau:
                return None
            canal["tampon"] += morceau
        ligne, canal["tampon"] = canal["tampon"].split(b"\n", 1)
        try:
            return json.loads(ligne.lstrip(b"\xff"))
        except ValueError:
            return {}

    def demander_qmp(self, commande, **arguments):
        message = {"execute": commande}
        if arguments:
            message["arguments"] = arguments
        self.qmp["prise"].sendall(json.dumps(message).encode() + b"\n")
        while True:
            reponse = self.lire(self.qmp, 20)
            if reponse is None:
                raise RuntimeError(f"pas de réponse de QEMU à {commande}")
            if "error" in reponse:
                raise RuntimeError(f"{commande} : {reponse['error']}")
            if "return" in reponse:
                return reponse["return"]

    def capturer(self, fichier):
        self.demander_qmp("screendump", filename=os.path.abspath(fichier), format="png")

    def agent_present(self):
        """Vrai si l'agent dans iMuS répond à cette demande précise."""
        self.numero += 1
        message = {"execute": "guest-sync", "arguments": {"id": self.numero}}
        self.qga["prise"].sendall(json.dumps(message).encode() + b"\n")
        fin = time.monotonic() + 4
        while time.monotonic() < fin:
            reponse = self.lire(self.qga, max(0.1, fin - time.monotonic()))
            if reponse and reponse.get("return") == self.numero:
                return True
        return False

    def demander_agent(self, commande, **arguments):
        self.qga["prise"].sendall(
            json.dumps({"execute": commande, "arguments": arguments}).encode() + b"\n")
        reponse = self.lire(self.qga, 30)
        if not reponse or "return" not in reponse:
            raise RuntimeError(f"agent : {commande} : {reponse}")
        return reponse["return"]

    def executer(self, commande, delai=60):
        """Exécute une commande dans iMuS. Renvoie (code, texte)."""
        pid = self.demander_agent(
            "guest-exec", path="/bin/sh", arg=["-c", commande], **{"capture-output": True})["pid"]
        fin = time.monotonic() + delai
        while time.monotonic() < fin:
            etat = self.demander_agent("guest-exec-status", pid=pid)
            if etat["exited"]:
                texte = b"".join(base64.b64decode(etat.get(c, "")) for c in ("out-data", "err-data"))
                return etat.get("exitcode", 1), texte.decode(errors="replace").strip()
            time.sleep(0.5)
        return 124, "délai dépassé"

    def arreter(self):
        self.processus.kill()
        self.processus.wait()
        shutil.rmtree(self.dossier, ignore_errors=True)


def attendre(condition, delai):
    fin = time.monotonic() + delai
    while time.monotonic() < fin:
        if condition():
            return True
        time.sleep(3)
    return False


def tester(iso, nom, uefi, captures):
    """Renvoie la liste des problèmes trouvés."""
    print(f"\n=== Démarrage {nom} ===", flush=True)
    problemes = []

    def noter(description, reussi, detail=""):
        print(f"  {'OK    ' if reussi else 'ÉCHEC '} {description}", flush=True)
        if not reussi:
            problemes.append(f"{nom} : {description}")
            if detail:
                print("         " + detail.replace("\n", "\n         "), flush=True)

    machine = Machine(iso, uefi)
    prefixe = os.path.join(captures, "uefi" if uefi else "bios")
    try:
        time.sleep(10)
        machine.capturer(f"{prefixe}-1-menu.png")
        demarre = attendre(machine.agent_present, 420)
        noter("le système démarre", demarre)
        if not demarre:
            machine.capturer(f"{prefixe}-2-bloque.png")
            return problemes

        bureau = attendre(lambda: machine.executer("pgrep -u imus -x xfdesktop")[0] == 0, 240)
        noter("le bureau s'affiche", bureau)
        time.sleep(15)
        machine.capturer(f"{prefixe}-2-bureau.png")

        for description, commande in CONTROLES:
            code, texte = machine.executer(commande)
            noter(description, code == 0, texte)
        if uefi:
            code, texte = machine.executer(f"od -An -t u1 -j4 -N1 {SECUREBOOT} | grep -qw 1")
            noter("Secure Boot est actif", code == 0, texte)

        _, texte = machine.executer("systemctl --failed --no-legend --plain")
        print(f"  Services en erreur : {texte or 'aucun'}", flush=True)

        # L'installateur s'ouvre-t-il avec le thème iMuS ?
        machine.executer(
            "DISPLAY=:0 XAUTHORITY=/home/imus/.Xauthority "
            "setsid calamares -d > /tmp/calamares.log 2>&1 < /dev/null &")
        time.sleep(25)
        code, _ = machine.executer("pgrep -x calamares")
        _, journal = machine.executer("tail -n 15 /tmp/calamares.log")
        noter("l'installateur s'ouvre", code == 0, journal)
        machine.capturer(f"{prefixe}-3-installateur.png")
        machine.executer("pkill -x calamares")

        if uefi:   # une fois suffit : le système est le même dans les deux modes
            print("  --- Sécurité", flush=True)
            for description, commande in SECURITE:
                code, texte = machine.executer(commande, 240)
                noter(description, code == 0, texte[-1500:])
            _, texte = machine.executer(
                f"find {IMAGE} -xdev -type f -perm /6000 | sed 's|^{IMAGE}||' | sort | tr '\\n' ' '", 120)
            print(f"  Programmes à droits élevés : {texte}", flush=True)
            _, texte = machine.executer(
                "lynis audit system --quick --no-colors > /tmp/lynis.txt 2>&1; "
                "grep -E '^(warning|hardening_index)' /var/log/lynis-report.dat", 300)
            print("  Audit Lynis :\n    " + texte.replace("\n", "\n    "), flush=True)
    except (RuntimeError, OSError) as probleme:
        noter("le test est allé au bout", False, str(probleme))
    finally:
        machine.arreter()
    return problemes


def main():
    lecteur = argparse.ArgumentParser(description="Teste une ISO d'iMuS")
    lecteur.add_argument("iso")
    lecteur.add_argument("--captures", default="captures")
    options = lecteur.parse_args()
    os.makedirs(options.captures, exist_ok=True)

    problemes = tester(options.iso, "UEFI avec Secure Boot", True, options.captures)
    problemes += tester(options.iso, "BIOS", False, options.captures)

    if problemes:
        print("\nProblèmes trouvés :")
        for probleme in problemes:
            print(f"  - {probleme}")
        sys.exit(1)
    print("\nTout est bon.")


if __name__ == "__main__":
    main()
