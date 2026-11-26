# Flagship Projects Knowledge Base

This document contains in-depth architectural and implementation breakdowns of Samarth Patki's key projects. Downstream agents (Job Hunting, Cold Outreach, Resume Customizer) use these details to draw verified metrics, technical depth, and specific implementation highlights.

---

## 1. Enterprise Multimodal Ingestion Pipeline (Admin Panel for AI)

### Overview
A high-throughput, multimodal document ingestion and processing engine built to ingest heterogenous enterprise media and continuously feed an intelligent conversational RAG chatbot.

### Core Architecture & Technical Highlights
- **Omnichannel Ingestion:**
  - **Documents:** Parses structured and unstructured formats including PDF, DOCX, CSV, Excel, TXT, and Markdown. Implemented table extraction, OCR for scanned documents, and structure-preserving layout analysis.
  - **Audio & Video:** Automatic speech-to-text pipeline utilizing Whisper and Gemini multimodal models with speaker diarization, audio normalization, and precise timestamping.
  - **External Streaming Sources:** Seamless ingestion of YouTube video URLs via transcript extraction fallbacks and Zoom Cloud Recordings via authorized OAuth webhooks.
- **Processing & Context Layer:**
  - **Semantic Chunking:** Context-aware document chunking using semantic boundaries and recursive character splitting to prevent fragmented context windows.
  - **Vector Embeddings & Storage:** Generated high-dimensional dense embeddings stored in vector databases with rich metadata tagging (source lineage, timestamps, author, access controls).
  - **Deduplication & Hygiene:** Document hash verification and content deduplication preventing redundant vector writes.
- **Admin Control Plane:**
  - Real-time pipeline monitoring dashboard displaying ingestion queues, failure retries, chunk inspection, and manual re-indexing controls.
  - Role-based access control (RBAC) ensuring tenant and user document isolation.

### Key Metrics & Pitch Angle
- **Impact:** Unified 6+ disparate data ingestion formats into a single automated pipeline, cutting manual data curation time by **70%** and ensuring the conversational chatbot always operates on live, verified corporate knowledge.

---

## 2. Kisan Setu AI (Conversational Agronomic Decision Engine)

### Overview
A domain-specialized AI assistant designed to empower farmers with actionable farm health diagnostics, crop yield forecasting, and real-time agricultural advisory.

### Core Architecture & Technical Highlights
- **Agronomic Intelligence Engine:**
  - **Yield Forecasting:** Correlates historical soil nutrition data (Nitrogen, Phosphorus, Potassium - NPK levels), local climate historical trends, and satellite NDVI indices to forecast crop harvest volume.
  - **Crop Disease Diagnostics:** Multimodal image recognition pipeline enabling farmers to upload photos of diseased crops to receive instantaneous identification of pathogens and treatment recommendations.
- **Vernacular Accessibility Layer:**
  - **Speech-First Design:** Implemented low-latency speech-to-text (STT) and text-to-speech (TTS) interfaces supporting regional Indic languages to ensure complete accessibility for non-English speaking and low-literacy farmers.
- **Actionable Advisory Services:**
  - Real-time precision irrigation schedules based on hyper-local weather forecast APIs.
  - Automated dosage calculation for fertilizers and pesticides to reduce agricultural runoff and cost.
  - Live Mandi (agricultural market) price aggregation and government subsidy matching algorithms.

### Key Metrics & Pitch Angle
- **Impact:** Provided accessible, scientific farm insights directly to rural farmers over voice, increasing crop yield predictability and lowering fertilizer overuse by **20%**.

---

## 3. ReportsVault – Legal AI Document Platform

### Overview
A production-grade, enterprise legal document analysis platform that automates contract analysis, legal research, and automated document editing.

### Core Architecture & Technical Highlights
- **Multi-Agent LangGraph Workflows:** Orchestrated specialized agent nodes (Document Analyzer, Citation Verifier, Risk Assessor) coordinating over a shared state graph.
- **RAG with Citation Enforcement:** Strict citation verification guaranteeing that every generated answer is grounded in specific contract clauses with page and paragraph citations.
- **Security & Privacy:** Automated PII (Personally Identifiable Information) redaction pipeline before prompt submission.
- **LLM Gateway & Gateway Routing:** Fallback model routing between small, high-throughput models (SLMs) and deep reasoning models, reducing latency by **35%** and inference costs by **25%**.
- **Hybrid Search & In-Chat Editing:** Combined Elasticsearch BM25 sparse retrieval with dense vector search; integrated OnlyOffice live document editing directly into the AI chat interface.

---

## 4. WashAgents – AI-Powered IoT Carwash Platform

### Overview
A connected IoT mobile and cloud platform integrating autonomous agents with physical carwash hardware for intelligent operations and demand forecasting.

### Core Architecture & Technical Highlights
- **Real-Time IoT & MQTT:** Bidirectional MQTT protocol communication between Flutter mobile clients and carwash controllers for live equipment monitoring and wash-bay telemetry.
- **Agentic Operational Insights:** LLM agent analyzing water usage, chemical levels, and peak wash hours to recommend dynamic pricing and predictive maintenance.
- **Live User Experience:** Integrated iOS 16+ LiveActivities and dynamic notifications showing real-time wash progress directly on the user's lock screen.

---

## 5. FinSense – On-Device Personal Finance Coach

### Overview
A privacy-first mobile finance application that provides localized AI spending insights without sending sensitive financial transaction data off-device.

### Core Architecture & Technical Highlights
- **Native Android Engineering:** Built with Jetpack Compose, Kotlin, Room DB, and clean MVVM architecture.
- **Edge RAG Engine:** On-device document retrieval and categorized transaction vector indexing for zero-latency, private financial recommendations.

---

## 6. StoryLoomTV – AI Voice-Driven Interactive Storytelling

### Overview
An interactive voice-controlled storytelling application built specifically for Android TV, where user speech dynamically steers branching storylines in real time.

### Core Architecture & Technical Highlights
- **Android TV Interface:** Optimized for 10-foot television viewing with leanback directional navigation and voice input.
- **Dynamic Story Generation:** Real-time story synthesis with context memory tracking character arcs, player choices, and branching decision trees.
