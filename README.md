# iMuS

Un système Linux pour apprendre la cybersécurité et s'en servir tous les jours.
iMuS est basé sur Debian 13, avec le bureau XFCE.

- **Tous les jours** : Firefox (avec bloqueur de publicités), LibreOffice, Thunderbird, VLC, GIMP
- **Sécurité** : une soixantaine d'outils rangés par thème dans le menu, avec un exemple pour chacun
- **Portable** : pilotes Wi-Fi, son et graphiques inclus, démarrage avec Secure Boot
- **Installation graphique**, même sans Internet

## 1. Construire l'ISO avec GitHub

1. Crée un compte sur <https://github.com>, si tu n'en as pas.
2. Crée un dépôt nommé `imus`, en **Public**. En privé, l'espace gratuit est trop petit pour l'ISO.
3. Sur la page du dépôt, clique sur **uploading an existing file**.
4. Glisse **tout le contenu** du dossier du projet, y compris `.github`, puis clique sur **Commit changes**.
5. Ouvre l'onglet **Actions** : « ISO iMuS » se lance tout seul.
6. À la fin, ouvre l'exécution. En bas, dans **Artifacts**, tu trouves :
   - `iMuS-0.1-amd64.iso`, l'image du système (gardée 30 jours) ;
   - `captures-et-journaux`, les captures d'écran du test et les journaux.

Une croix rouge à l'étape « Tester l'ISO » n'empêche pas de télécharger l'ISO, mais lis le résumé avant de l'utiliser.

## 2. Mettre iMuS sur une clé USB

Il faut une clé de 8 Go ou plus. **Tout son contenu sera effacé.**

1. Télécharge Rufus sur <https://rufus.ie>.
2. Choisis ta clé, puis l'ISO, et clique sur **Démarrer**.
3. Si Rufus demande le mode d'écriture, choisis **Image DD**.

## 3. Démarrer le portable

1. Branche la clé et allume le portable en appuyant plusieurs fois sur la touche du menu de démarrage (souvent F12, F9, F8 ou Échap).
2. Choisis la clé USB, puis « Essayer ou installer iMuS ».
3. iMuS démarre **sans rien modifier sur le disque**. Vérifie le Wi-Fi, le son et le pavé tactile.

Session d'essai : utilisateur `imus`, mot de passe `live`.

## 4. Installer iMuS

**Sauvegarde d'abord les fichiers du portable.** « Effacer le disque » supprime tout, Windows compris. Pour garder Windows, choisis « Installer à côté ».

Double-clique sur **Installer iMuS** sur le bureau et suis les étapes. Il faut 20 Go libres.

**Coche « Chiffrer le système »** à l'étape des partitions. Sans chiffrement, celui qui vole le portable peut lire tous tes fichiers, même sans ton mot de passe.

Les correctifs de sécurité s'installent ensuite tout seuls. Pour tout mettre à jour toi-même, dans un terminal :

```
sudo apt update
sudo apt full-upgrade
```

## Sécurité

Vérifié à chaque construction, dans iMuS en marche :

- le pare-feu est actif et aucun service n'écoute le réseau ;
- les mises à jour de sécurité sont automatiques ;
- le noyau est durci et AppArmor est actif ;
- aucun compte, mot de passe ou clé n'est livré dans l'ISO ;
- Secure Boot fonctionne.

La recherche d'imprimantes réseau est éteinte. Pour l'activer chez toi : `sudo systemctl enable --now avahi-daemon`.

La session d'essai a un mot de passe connu de tous (`live`) : ne t'en sers pas pour des choses privées.

Une ISO vieillit : au-delà d'un mois, relance la construction (onglet **Actions**, puis **Run workflow**) avant d'installer.

## Personnaliser

| Pour changer | Modifie |
| --- | --- |
| Les logiciels installés | `config/package-lists/` |
| Le menu des outils de sécurité | `config/includes.chroot_after_packages/usr/share/imus/outils.txt` |
| Le logo et le fond d'écran | `artwork/` (ouvre `apercu.html` pour voir le résultat) |
| Le bureau (thème, barre des tâches) | `config/includes.chroot_after_packages/etc/skel/.config/xfce4/` |
| Le menu de démarrage de la clé | `config/bootloaders/grub-pc/` |
| L'installateur | `config/includes.chroot_after_packages/etc/calamares/` |
| Le numéro de version | `imus.conf` |

Chaque modification envoyée sur GitHub reconstruit l'ISO.

## À savoir

- Metasploit, Burp Suite et Ghidra ne sont pas dans Debian, donc pas dans iMuS. Ils s'installent depuis leur site officiel.
- N'utilise les outils que sur tes propres appareils, ou avec un accord écrit. Le reste est puni par la loi.
- iMuS est un projet indépendant, ni affilié à Debian ni approuvé par Debian.
