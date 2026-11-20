# Lo que tienes que reunir antes de abrir la sesión

## Imprescindible
- [ ] **Credencial de BD de solo lectura** (la de la sesión anterior) → va a `.env.local`
- [ ] **Scripts / repo del pipeline anterior** (Python de cuotas y mensajes) → `legacy/scripts/`
- [ ] **Prompts o instrucciones** que usabas en la sesión de Code para pedir los reportes → `legacy/prompts/`
- [ ] **2–3 ejemplos reales de cada reporte** (Excel de 8 hojas, textos de WhatsApp/correo) → `legacy/ejemplos/`
- [ ] **API key de Anthropic** (console.anthropic.com) con un límite de gasto configurado
- [ ] **Lista de correos** del equipo que tendrá acceso

## Importante
- [ ] Repo nuevo en GitHub (ej. `saturno-portal-reportes`) — privado
- [ ] Proyecto en Vercel conectado a ese repo
- [ ] BD auxiliar propia (Supabase o Neon, plan gratis) para logs e histórico
- [ ] 10–20 **preguntas reales** que el equipo te hace hoy → completan el set de evaluación

## A validar con terceros
- [ ] **Avilatek**: ¿pueden crear un rol dedicado de solo lectura y vistas sin PII?
- [ ] **Tu manager / Jurídica de Polar**: OK para enviar datos agregados (sin PII) a una API
      de IA externa. El funnel maneja cédulas y documentos; esto conviene dejarlo por escrito.

## Estructura del repo al arrancar
```
saturno-portal-reportes/
├── CLAUDE.md
├── PROMPT_INICIAL.md
├── .env.example
├── .env.local          ← tú lo creas, NO se commitea
├── .gitignore          ← incluir .env.local
├── docs/
│   ├── PROYECTO.md
│   └── REPORTES.md
└── legacy/
    ├── scripts/
    ├── prompts/
    └── ejemplos/
```
