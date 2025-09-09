// Script de inicialização do MongoDB para desenvolvimento com Replica Set
print('Inicializando banco de dados Oleve com Replica Set...');

// Aguardar um pouco para garantir que o replica set esteja pronto
print('Aguardando Replica Set estar pronto...');
sleep(5000); // Aguardar 5 segundos

// Conectar ao banco de dados
db = db.getSiblingDB('oleve');

// Criar coleções se não existirem
db.createCollection('prompts');
db.createCollection('sessions');
db.createCollection('pins');

print('Coleções criadas: prompts, sessions, pins');

// Criar índices básicos para desenvolvimento
print('Criando índices...');

// Índices para prompts
db.prompts.createIndex({ "status": 1 });
db.prompts.createIndex({ "created_at": -1 });
db.prompts.createIndex({ "status": 1, "created_at": -1 });

// Índices para sessions
db.sessions.createIndex({ "prompt_id": 1 });
db.sessions.createIndex({ "stage": 1 });
db.sessions.createIndex({ "timestamp": -1 });
db.sessions.createIndex({ "prompt_id": 1, "stage": 1 });
db.sessions.createIndex({ "prompt_id": 1, "timestamp": -1 });

// Índices para pins
db.pins.createIndex({ "prompt_id": 1 });
db.pins.createIndex({ "status": 1 });
db.pins.createIndex({ "match_score": -1 });
db.pins.createIndex({ "pin_url": 1 });
db.pins.createIndex({ "prompt_id": 1, "status": 1 });
db.pins.createIndex({ "prompt_id": 1, "match_score": -1 });
db.pins.createIndex({ "prompt_id": 1, "status": 1, "match_score": -1 });

// Constraint único para evitar pins duplicados
try {
    db.pins.createIndex(
        { "prompt_id": 1, "pin_url": 1 },
        { unique: true, name: "unique_prompt_pin_url" }
    );
    print('Constraint único criado: prompt_id + pin_url');
} catch (error) {
    print('Constraint único já existe ou falhou ao criar');
}

print('Índices criados com sucesso!');

// Inserir dados de exemplo para desenvolvimento (opcional)
if (db.prompts.countDocuments() === 0) {
    print('Inserindo dados de exemplo...');
    
    // Prompt de exemplo
    const examplePrompt = {
        text: "boho minimalist bedroom",
        warmup_mode: "full",
        status: "completed",
        created_at: new Date(),
        updated_at: new Date()
    };
    
    const promptResult = db.prompts.insertOne(examplePrompt);
    const promptId = promptResult.insertedId;
    
    print(`Prompt de exemplo criado com ID: ${promptId}`);
    
    // Sessões de exemplo
    const exampleSessions = [
        {
            prompt_id: promptId,
            stage: "warmup",
            status: "completed",
            timestamp: new Date(),
            log: [
                "[10:30:15] Starting Pinterest warm-up",
                "[10:32:45] Warm-up completed successfully"
            ]
        },
        {
            prompt_id: promptId,
            stage: "scraping",
            status: "completed",
            timestamp: new Date(),
            log: [
                "[10:33:00] Starting Pinterest scraping",
                "[10:35:30] Scraped 25 unique pins"
            ]
        },
        {
            prompt_id: promptId,
            stage: "validation",
            status: "completed",
            timestamp: new Date(),
            log: [
                "[10:35:45] Starting AI validation",
                "[10:38:15] Validation completed: 18/25 pins approved"
            ]
        }
    ];
    
    db.sessions.insertMany(exampleSessions);
    print('Sessões de exemplo criadas');
    
    // Pins de exemplo
    const examplePins = [
        {
            prompt_id: promptId,
            image_url: "https://example.com/image1.jpg",
            pin_url: "https://pinterest.com/pin/123456",
            title: "Boho Minimalist Bedroom Design",
            description: "Beautiful boho minimalist bedroom with neutral tones",
            match_score: 0.85,
            status: "approved",
            ai_explanation: "Perfect match: boho style, minimalist approach, bedroom setting",
            metadata: {
                collected_at: new Date(),
                clip_score: 0.85,
                used_gemini: false
            }
        },
        {
            prompt_id: promptId,
            image_url: "https://example.com/image2.jpg",
            pin_url: "https://pinterest.com/pin/789012",
            title: "Modern Minimalist Bedroom",
            description: "Clean and simple bedroom design",
            match_score: 0.72,
            status: "approved",
            ai_explanation: "Good match: minimalist style, bedroom setting, but less boho elements",
            metadata: {
                collected_at: new Date(),
                clip_score: 0.72,
                used_gemini: false
            }
        },
        {
            prompt_id: promptId,
            image_url: "https://example.com/image3.jpg",
            pin_url: "https://pinterest.com/pin/345678",
            title: "Kitchen Design Ideas",
            description: "Modern kitchen renovation ideas",
            match_score: 0.35,
            status: "disqualified",
            ai_explanation: "Poor match: kitchen instead of bedroom, no boho or minimalist elements",
            metadata: {
                collected_at: new Date(),
                clip_score: 0.35,
                used_gemini: false
            }
        }
    ];
    
    db.pins.insertMany(examplePins);
    print('Pins de exemplo criados');
    
    print('Dados de exemplo inseridos com sucesso!');
} else {
    print('Banco já contém dados, pulando inserção de exemplos');
}

print('Inicialização do banco de dados concluída!');
print('MongoDB com Replica Set pronto para uso em desenvolvimento.');
