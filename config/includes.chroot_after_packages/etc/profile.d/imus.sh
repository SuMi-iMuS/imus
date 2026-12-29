# Beaucoup d'outils de sécurité sont dans /usr/sbin, que Debian cache par défaut
case ":$PATH:" in
    *:/usr/sbin:*) ;;
    *) PATH="/usr/local/sbin:/usr/sbin:/sbin:$PATH"; export PATH ;;
esac
