# Remote Desktop (Administration à distance)

Outil d'administration à distance client/serveur en Python, avec communications chiffrées (Fernet), gestion multi-agents, transfert de fichiers et capture multimédia.

> **Avertissement :** Ce projet a été développé dans un cadre strictement pédagogique (cours de sécurité Python). N'utilisez cet outil que sur vos propres machines ou dans un environnement de test autorisé.

---

## Architecture du projet

```text
src/
├── common/              # Code partagé entre l'agent et le serveur
│   ├── config.py        # Configuration globale (hôte, port, niveau et fichier de log)
│   ├── network.py       # Envoi/réception de paquets TCP chiffrés (Fernet) + framing longueur-préfixée
│   ├── protocol.py      # Types de messages + (dé)sérialisation des messages et des fichiers
│   └── logger.py        # Configuration centralisée des logs (terminal + logs/app.log)
├── client/              # Agent (machine contrôlée)
│   ├── config.py        # Configuration de l'agent (adresse du serveur, capture, logger AGENT)
│   ├── agent.py         # Boucle principale : connexion au serveur (avec reconnexion) et routage des commandes
│   ├── controller.py    # Implémentation des commandes côté agent (config réseau, recherche de fichier, shell, aide…)
│   └── capture.py       # Fonctions de capture de la machine : écran, webcam, audio, frappes clavier
└── server/              # Serveur (poste opérateur)
    ├── config.py        # Configuration du serveur (fenêtre d'affichage)
    ├── app.py           # Serveur multi-agents : accepte les connexions, envoie les commandes, CLI
    └── viewer.py        # Affichage du flux webcam (OpenCV)
```

---

## Prérequis

* **Python 3.14+** (conforme à `pyproject.toml` : `>=3.14,<3.16`)
* **Poetry** (gestion des dépendances)
* Compatible **Windows** et **Linux**

---

## Installation

1. **Cloner le dépôt :**

   ```bash
   git clone https://github.com/theMCooper/remote-desktop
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

4. **Configurer l'adresse du serveur côté agent :** Avant de lancer l'agent, modifiez l'adresse IP du serveur dans la configuration de l'agent (variable `SERVER` dans `src/client/config.py`) afin qu'il pointe bien vers votre serveur.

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

### Commandes serveur

| Commande | Description |
| :--- | :--- |
| `list` | Affiche la liste des agents connectés |
| `interact agent <id>` | Ouvre une session interactive avec l'agent `<id>` |
| `help` | Affiche le menu d'aide |
| `exit` | Arrête proprement le serveur |

### Commandes disponibles (une fois connecté à un agent)

| Commande | Description |
| :--- | :--- |
| `help` | Affiche la liste des commandes disponibles |
| `shell` | Ouvre un shell bash ou cmd interactif |
| `ipconfig` | Récupère la configuration réseau de la machine distante |
| `download <distant>` | Télécharge un fichier depuis l'agent vers le serveur |
| `upload <local> <distant>` | Envoie un fichier du serveur vers l'agent |
| `search <nom_fichier>` | Recherche un fichier sur la machine distante |
| `hashdump` | Récupère la base SAM (Windows) ou `/etc/shadow` (Linux) |
| `screenshot` | Prend une capture d'écran |
| `webcam_snapshot` | Prend une photo avec la webcam de l'agent |
| `webcam_stream` | Ouvre un flux vidéo en direct depuis la webcam (`q` pour quitter) |
| `record_audio <secondes>` | Enregistre le microphone de l'agent |
| `keylogger start \| stop \| dump` | Démarre, arrête ou récupère les frappes clavier (Windows et Linux X11) |
| `shutdown` | Ferme la session et arrête l'agent |

---

## Journalisation & Sécurité

* **Chiffrement :** Toutes les communications TCP transitent chiffrées via **AES-128 + HMAC (`cryptography.fernet`)** directement dans `network.py`.
* **Gestion des secrets :** La clé secrète est chargée via `.env` (`python-dotenv`) et n'est jamais commitée dans le dépôt.
* **Logs :** Les événements de l'agent (`AGENT`) sont enregistrés simultanément dans le terminal et dans `logs/app.log`.
