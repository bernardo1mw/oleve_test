// Script de inicialização do MongoDB
// Cria usuário e banco de dados para a aplicação

// Conecta ao banco admin
db = db.getSiblingDB('admin');

// Cria usuário para a aplicação
db.createUser({
  user: 'oleve_user',
  pwd: 'oleve_password',
  roles: [
    {
      role: 'readWrite',
      db: 'oleve'
    }
  ]
});

// Conecta ao banco da aplicação
db = db.getSiblingDB('oleve');

// Cria coleções com índices
db.createCollection('prompts');
db.createCollection('sessions');
db.createCollection('pins');

// Índices para prompts
db.prompts.createIndex({ "created_at": -1 });
db.prompts.createIndex({ "status": 1 });

// Índices para sessions
db.sessions.createIndex({ "prompt_id": 1 });
db.sessions.createIndex({ "stage": 1 });
db.sessions.createIndex({ "timestamp": -1 });

// Índices para pins
db.pins.createIndex({ "prompt_id": 1 });
db.pins.createIndex({ "status": 1 });
db.pins.createIndex({ "match_score": -1 });
db.pins.createIndex({ "prompt_id": 1, "pin_url": 1 }, { unique: true });

print('MongoDB inicializado com sucesso!');
print('- Usuário: oleve_user');
print('- Banco: oleve');
print('- Coleções: prompts, sessions, pins');
