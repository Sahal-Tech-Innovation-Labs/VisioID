import os

# Valeurs de test : les tests ne touchent jamais la vraie base ni l'IA
os.environ["DATABASE_URL"] = "postgresql://test:test@localhost:5432/test_inexistante"
os.environ["SECRET_KEY"] = "cle-secrete-de-test-uniquement-0123456789"
os.environ["GROQ_API_KEY"] = "cle-groq-factice"
os.environ["API2_IA_ACTIVEE"] = "false"
