# rowboat-mcp-http

Serveur MCP (Model Context Protocol) HTTP streamable pour interagir avec Rowboat avec maintien du contexte conversationnel.

## 🚀 Fonctionnalités

- **Contexte conversationnel persistant** : Maintient automatiquement l'historique complet des messages et le state Rowboat entre les appels
- **Support du streaming** : Tente d'activer le streaming HTTP pour voir les réponses des agents en temps réel
- **Visibilité des agents internes** : Affiche les messages des agents internes du flow Rowboat (avec `[Agent: name]`)
- **API MCP HTTP** : Exposition via `streamable_http_app()` de FastMCP
- **Authentification Bearer** : Protection optionnelle par token

## 📋 Prérequis

- Python 3.10+
- Une instance Rowboat accessible (self-hosted ou cloud)
- API Key Rowboat et Project ID

## 🔧 Installation

```bash
# Clone le repo
git clone <repo-url>
cd rowboat-mcp-http

# Installe les dépendances
pip install -e .
```

## ⚙️ Configuration

Configure les variables d'environnement :

```bash
# Obligatoires
export ROWBOAT_PROJECT_ID="your-project-id"
export ROWBOAT_API_KEY="your-api-key"

# Optionnels
export ROWBOAT_HOST="http://localhost:3000"  # Défaut: http://rowboat:3000
export AUTH_TOKEN="your-mcp-auth-token"      # Protection du serveur MCP
export PORT="8000"                            # Défaut: 8000
```

## 🏃 Démarrage

```bash
# Via la commande installée
rowboat-mcp-http

# Ou via Python
python -m uvicorn src.server:app --host 0.0.0.0 --port 8000
```

Le serveur MCP sera accessible sur `http://localhost:8000`

## 🐳 Docker

```bash
# Build
docker build -t rowboat-mcp-http .

# Run
docker run -p 8000:8000 \
  -e ROWBOAT_PROJECT_ID="your-project-id" \
  -e ROWBOAT_API_KEY="your-api-key" \
  -e ROWBOAT_HOST="http://rowboat:3000" \
  rowboat-mcp-http
```

## 📚 Utilisation des Tools MCP

Le serveur expose 3 tools MCP :

### 1. `rowboat_chat`

Envoie un message à Rowboat en maintenant le contexte de la conversation.

**Paramètres :**
- `message` (string, requis) : Le message utilisateur à envoyer
- `workflow_id` (string, optionnel) : ID d'un workflow spécifique (sinon utilise le workflow de production)
- `reset_context` (bool, optionnel) : Si `true`, réinitialise la conversation avant d'envoyer le message

**Exemple :**
```json
{
  "message": "Bonjour, peux-tu m'aider ?",
  "workflow_id": null,
  "reset_context": false
}
```

**Réponse :**
La réponse inclut tous les messages des agents, avec les messages internes affichés comme `[Agent: AgentName] message`

### 2. `get_conversation_state`

Affiche l'état actuel de la conversation (historique et state Rowboat).

**Paramètres :** Aucun

**Exemple de réponse :**
```
📊 Conversation State

Total messages: 4
State: {
  "last_agent_name": "MainAgent"
}

Recent messages:
  [user]: Bonjour, peux-tu m'aider ?...
  [assistant] (external from MainAgent): Bonjour ! Oui, je peux vous aider...
```

### 3. `reset_conversation`

Réinitialise complètement l'historique de conversation.

**Paramètres :** Aucun

**Réponse :**
```
✅ Conversation réinitialisée. Le prochain message démarrera une nouvelle conversation.
```

## 🔄 Fonctionnement du Contexte

Le serveur maintient automatiquement :

1. **L'historique complet des messages** : Tous les messages user et assistant sont conservés dans `ctx.metadata["rowboat_messages"]`
2. **Le state Rowboat** : Le state retourné par Rowboat est stocké dans `ctx.metadata["rowboat_state"]` et passé à chaque requête

Cela permet à Rowboat de :
- Maintenir le contexte conversationnel
- Naviguer entre les agents du flow
- Conserver les informations de session

## 🌊 Support du Streaming

Le code tente d'activer le streaming HTTP avec Rowboat en :
1. Ajoutant `"stream": true` dans le payload
2. Parsant les réponses en format SSE (Server-Sent Events)
3. Accumulant les chunks JSON streamés

Si Rowboat ne supporte pas le streaming, le serveur bascule automatiquement en mode requête/réponse standard.

## 🔐 Authentification

Si `AUTH_TOKEN` est défini, toutes les requêtes au serveur MCP doivent inclure :

```
Authorization: Bearer <AUTH_TOKEN>
```

## 📊 Architecture

```
Client MCP (OpenWebUI, etc.)
    ↓ HTTP/WS
Serveur MCP (FastMCP)
    ↓ Bearer Auth
rowboat_chat tool
    ↓ HTTP POST (avec streaming)
Rowboat API
    ↓
Workflow Rowboat (agents)
```

## 🐛 Débogage

Pour voir les logs détaillés :

```bash
export LOG_LEVEL=DEBUG
rowboat-mcp-http
```

## 📝 Exemple de Flow Complet

```python
# 1. Premier message
response1 = rowboat_chat(message="Bonjour")
# → Rowboat répond, le state et l'historique sont sauvegardés

# 2. Message suivant (le contexte est automatiquement maintenu)
response2 = rowboat_chat(message="Quels sont vos services ?")
# → Rowboat a accès à tout l'historique précédent

# 3. Voir l'état
state = get_conversation_state()
# → Affiche l'historique et le state

# 4. Réinitialiser si besoin
reset_conversation()
# → Nouvelle conversation
```

## 🤝 Contribution

Les PRs sont bienvenues !

## 📄 Licence

MIT
