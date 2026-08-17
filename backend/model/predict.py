"""
Prediction module for BERT Fake News Detection.
Loads the trained model and provides prediction functions.
"""

import os
import torch
import torch.nn.functional as F
from transformers import BertTokenizer

from backend.config import Config
from backend.model.bert_model import BERTFakeNewsClassifier


class FakeNewsPredictor:
    """
    Singleton-style predictor class that loads the BERT model once
    and provides prediction methods.
    """

    def __init__(self):
        self.device = torch.device("cpu")  # Use CPU for inference (works everywhere)
        self.model = None
        self.tokenizer = None
        self.is_loaded = False

    def load_model(self):
        """
        Load the trained BERT model and tokenizer from disk.
        Called once during application startup.
        """
        print("[INFO] Loading BERT model for inference...")

        model_path = os.path.join(Config.MODEL_SAVE_PATH, "bert_fake_news.pt")

        if not os.path.exists(model_path):
            print("[WARNING] No trained model found. Using untrained model for demo.")
            print("[INFO] Run 'python -m backend.model.train' to train the model first.")

            # Initialize untrained model for demo purposes
            self.model = BERTFakeNewsClassifier(n_classes=Config.NUM_CLASSES)
            self.tokenizer = BertTokenizer.from_pretrained(Config.MODEL_NAME)
        else:
            # Load tokenizer
            if os.path.exists(os.path.join(Config.MODEL_SAVE_PATH, "vocab.txt")):
                self.tokenizer = BertTokenizer.from_pretrained(Config.MODEL_SAVE_PATH)
            else:
                self.tokenizer = BertTokenizer.from_pretrained(Config.MODEL_NAME)

            # Load model
            self.model = BERTFakeNewsClassifier(n_classes=Config.NUM_CLASSES)
            self.model.load_state_dict(
                torch.load(model_path, map_location=self.device)
            )

        self.model = self.model.to(self.device)
        self.model.eval()
        self.is_loaded = True
        print("[INFO] Model loaded successfully!")

    def predict(self, text: str) -> dict:
        """
        Predict whether a news article is fake or real.

        Args:
            text (str): The news article text to classify.

        Returns:
            dict: {
                "prediction": "FAKE" or "REAL",
                "confidence": float (0-100),
                "probabilities": {"FAKE": float, "REAL": float},
                "text_length": int,
                "status": "success"
            }
        """
        if not self.is_loaded:
            self.load_model()

        # Validate input
        if not text or not text.strip():
            return {
                "prediction": None,
                "confidence": 0,
                "probabilities": {"FAKE": 0, "REAL": 0},
                "error": "Empty text provided",
                "status": "error"
            }

        # Tokenize the input text
        encoding = self.tokenizer.encode_plus(
            text,
            add_special_tokens=True,
            max_length=Config.MAX_LEN,
            return_token_type_ids=False,
            padding="max_length",
            truncation=True,
            return_attention_mask=True,
            return_tensors="pt"
        )

        input_ids = encoding["input_ids"].to(self.device)
        attention_mask = encoding["attention_mask"].to(self.device)

        # Make prediction
        with torch.no_grad():
            outputs = self.model(input_ids=input_ids, attention_mask=attention_mask)
            probabilities = F.softmax(outputs, dim=1)

        # Extract results
        probs = probabilities.cpu().numpy()[0]
        predicted_class = int(torch.argmax(probabilities, dim=1).cpu().numpy()[0])
        confidence = float(probs[predicted_class]) * 100

        result = {
            "prediction": Config.LABELS[predicted_class],
            "confidence": round(confidence, 2),
            "probabilities": {
                "FAKE": round(float(probs[0]) * 100, 2),
                "REAL": round(float(probs[1]) * 100, 2)
            },
            "text_length": len(text),
            "tokens_used": min(len(self.tokenizer.tokenize(text)), Config.MAX_LEN),
            "max_tokens": Config.MAX_LEN,
            "status": "success"
        }

        return result


# Global predictor instance (loaded once)
predictor = FakeNewsPredictor()