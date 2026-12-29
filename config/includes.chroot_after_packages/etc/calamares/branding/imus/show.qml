// Diaporama affiché pendant l'installation d'iMuS
import QtQuick 2.0
import calamares.slideshow 1.0

Presentation {
    id: presentation

    function onActivate() { minuteur.running = true }
    function onLeave() { minuteur.running = false }

    Timer {
        id: minuteur
        interval: 15000
        repeat: true
        onTriggered: presentation.goToNextSlide()
    }

    Rectangle {
        anchors.fill: parent
        color: "#16202B"
        z: -1
    }

    Slide {
        Image {
            id: image1
            source: "logo.png"
            width: 160; height: 160
            fillMode: Image.PreserveAspectFit
            anchors.centerIn: parent
            anchors.verticalCenterOffset: -60
        }
        Text {
            anchors.top: image1.bottom
            anchors.topMargin: 24
            anchors.horizontalCenter: parent.horizontalCenter
            width: 560
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            color: "#EFE6D2"
            font.pixelSize: 20
            text: "Installation d'iMuS en cours. Cela prend quelques minutes."
        }
    }

    Slide {
        Text {
            anchors.centerIn: parent
            width: 560
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            color: "#EFE6D2"
            font.pixelSize: 20
            text: "Les outils de sécurité sont rangés par thème dans le menu iMuS. Chaque fiche donne un exemple de commande."
        }
    }

    Slide {
        Text {
            anchors.centerIn: parent
            width: 560
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            color: "#EFE6D2"
            font.pixelSize: 20
            text: "Le pare-feu est déjà actif. Pour mettre iMuS à jour : sudo apt update, puis sudo apt full-upgrade."
        }
    }
}
