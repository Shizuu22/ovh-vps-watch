# Surveillance VPS OVH en France

Vérifie toutes les 5 minutes si un VPS OVHcloud (gamme 2027) est commandable
dans un datacenter français (Gravelines, Strasbourg, Roubaix, Paris) et envoie
une notification urgente sur votre téléphone avec un bouton « Commander ».

Gratuit : tourne sur GitHub Actions, notifications via ntfy.sh, API publique OVH.

## Installation (10 minutes)

### 1. Recevoir les alertes sur le téléphone
1. Installez l'app **ntfy** (iOS / Android, gratuite, sans compte).
2. Appuyez sur **+** et abonnez-vous à un nom de canal **secret et difficile à deviner**,
   par exemple `vps-ovh-alerte-7k2m9q4x`. Toute personne qui connaît ce nom peut lire
   ou envoyer des messages sur ce canal, donc ne le partagez pas.

### 2. Mettre le code sur GitHub
1. Créez un nouveau dépôt **public** sur GitHub (Actions est illimité sur un dépôt public ;
   en privé, le quota gratuit ne suffit pas pour une vérification toutes les 5 minutes).
2. Envoyez-y ces fichiers en gardant l'arborescence :
   ```
   check_ovh_vps.py
   .github/workflows/ovh-vps-watch.yml
   README.md
   ```

### 3. Renseigner le canal ntfy (en secret)
Dans le dépôt : **Settings → Secrets and variables → Actions → New repository secret**
- Name : `NTFY_TOPIC`
- Secret : votre nom de canal (ex. `vps-ovh-alerte-7k2m9q4x`)

Le nom reste secret même si le dépôt est public.

### 4. Tester
Onglet **Actions → Surveillance VPS OVH France → Run workflow**.
Ouvrez le résultat : la liste des offres surveillées et leur état s'affiche.

Pour tester la notification elle-même, envoyez un message depuis le site
https://ntfy.sh/app sur votre canal, ou ajoutez temporairement la variable
`DATACENTERS` = `WAW` (Varsovie, souvent en stock) puis relancez.

## Réglages optionnels
Dans **Settings → Secrets and variables → Actions → onglet Variables** :

| Variable      | Défaut             | Exemple                                   |
|---------------|--------------------|-------------------------------------------|
| `PLAN_FILTER` | `2027`             | `VPS-2,VPS-3` pour ne surveiller que ces offres |
| `DATACENTERS` | `GRA,SBG,RBX,PAR`  | `GRA` pour Gravelines uniquement          |

Si aucune offre ne correspond au filtre, l'exécution affiche la liste des noms
d'offres existants pour vous aider à l'ajuster.

## Bon à savoir
- Tant qu'un VPS est disponible, vous recevez une alerte à chaque vérification (toutes les ~5 min).
  Désactivez le workflow une fois votre VPS commandé (**Actions → … → Disable workflow**).
- GitHub peut décaler les tâches planifiées de quelques minutes aux heures chargées.
- GitHub suspend les tâches planifiées d'un dépôt sans activité depuis 60 jours :
  un e-mail vous prévient, il suffit de cliquer pour réactiver.
- Pour commander vite : soyez déjà connecté à votre compte OVH avec un moyen de paiement enregistré.
