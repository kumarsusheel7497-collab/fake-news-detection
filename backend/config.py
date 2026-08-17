import os

class Config:
    # Use DistilBERT instead of BERT - 60% smaller, 2x faster, similar accuracy!
    MODEL_NAME = "distilbert-base-uncased"
    
    MAX_LEN = 128           # Reduced from 256 (2x faster)
    BATCH_SIZE = 32          # Increased from 16 (better utilization)
    EPOCHS = 2               # Reduced from 3 (still gets good accuracy)
    LEARNING_RATE = 2e-5
    NUM_CLASSES = 2
    MODEL_SAVE_PATH = os.path.join(os.path.dirname(__file__), "model", "saved_model")
    DEVICE = "cuda"
    LABELS = {0: "FAKE", 1: "REAL"}
    SECRET_KEY = "fake-news-detector-secret-key"