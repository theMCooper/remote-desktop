# Remote Desktop (Administration à distance)

Outil d'administration à distance client/serveur en Python, avec communications chiffrées (Fernet), gestion multi-agents, transfert de fichiers et capture multimédia.

> **Avertissement :** Ce projet a été développé dans un cadre strictement pédagogique (cours de sécurité Python). N'utilisez cet outil que sur vos propres machines ou dans un environnement de test autorisé.

---

## Architecture du projet

```text
src/
├── common/
│   ├── network.py     # Envoi/réception de paquets TCP chiffrés (Fernet)
│   ├── protocol.py    # Constantes et types de messages du protocole
│   └── logger.py      # Configuration des logs
├── client/
│   ├── agent.py       # Boucle principale de l'agent
│   └── capture.py     # Screenshot, webcam, audio et keylogger
└── server/
    ├── app.py         # Serveur multi-agents et interface en ligne de commande
    ├── controller.py  # Gestion des commandes côté serveur
    └── viewer.py      # Affichage du flux webcam (OpenCV)
```

---

## Prérequis

* **Python 3.12+**
* **Poetry** (gestion des dépendances)

---

## Installation

1. **Cloner le dépôt :**

   ```bash
   git clone <url-du-depot>
   cd remote-desktop
   ```

2. **Installer les dépendances Python :**

   ```bash
   poetry install
   ```

3. **Configurer la clé de chiffrement :** Générez une clé Fernet :

   ```bash
   poetry run python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
   ```

   Créez un fichier `.env` à la racine du projet (ignoré par Git) et ajoutez la clé générée :

   ```env
   RAT_SECRET_KEY=votre_cle_fernet_ici
   ```

   *(Le serveur et l'agent refusent de démarrer si cette variable est absente ou invalide.)*

4. **Configurer l'adresse du serveur côté agent :** Avant de lancer l'agent, pensez à modifier l'adresse IP  du serveur dans la configuration de l'agent (variable SERVER dans`src/client/config.py`) afin qu'il pointe bien vers votre serveur et ne tente pas de se connecter n'importe où.

---

## Utilisation

### Lancer le serveur

```bash
poetry run server
```

### Lancer un agent

```bash
poetry run agent
```

### Commandes disponibles (une fois connecté à un agent)

| Commande | Description |
| :--- | :--- |
| `shell` | Exécute une commande système sur l'agent et renvoie la sortie |
| `download <distant> <local>` | Télécharge un fichier depuis l'agent vers le serveur |
| `upload <local> <distant>` | Envoie un fichier du serveur vers l'agent |
| `screenshot` | Prend une capture d'écran (Windows, X11) |
| `webcam_snapshot` | Prend une photo avec la webcam de l'agent |
| `webcam_stream` | Ouvre un flux vidéo en direct depuis la webcam (`q` pour quitter) |
| `record_audio <secondes>` | Enregistre le microphone de l'agent |
| `keylogger start \| stop \| dump` | Démarre, arrête ou récupère les frappes clavier (Windows et Linux X11) |
| `shutdown` | Ferme la session et arrête l'agent |

---

## Sécurité

* Toutes les communications TCP transitent chiffrées via **AES-128 + HMAC (`cryptography.fernet`)** directement dans `network.py`.
