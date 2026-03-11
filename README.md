# CognitiveForge Management Platform

CognitiveForge is a state-of-the-art management platform designed for SaaS operations. It integrates AI-driven insights, task scheduling, and contract management into a seamless, high-performance interface.

## 🚀 Key Features

- **AI Strategist**: Leverages Google Gemini to provide deep, actionable insights based on live system data.
- **Smart Scheduler**: Optimizes workload and suggests strategic transformations for jobs and work orders.
- **Unified Dashboard**: Real-time stats and activity tracking for contracts, jobs, and operations.
- **Role-Based Access**: Specialized views for Admins, Managers, and Contractors.
- **Interactive Search**: Global search functionality across all operational layers.

## 🛠️ Tech Stack

- **Backend**: Flask (Python)
- **Database**: SQLite3
- **AI Integration**: Google Generative AI (Gemini)
- **Frontend**: Vanilla HTML/CSS/JS with a focus on premium aesthetics.

## 📋 Installation & Setup

1. **Clone the repository**:
   ```bash
   git clone <your-repository-url>
   cd pro
   ```

2. **Set up a virtual environment** (optional but recommended):
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**:
   Create a `.env` file in the root directory and add your Gemini API key:
   ```env
   GEMINI_API_KEY=your_api_key_here
   ```

5. **Initialize the database**:
   ```bash
   python models.py
   ```

6. **Run the application**:
   ```bash
   python app.py
   ```
   The app will be available at `http://localhost:5000`.

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📄 License

Internal use only.
