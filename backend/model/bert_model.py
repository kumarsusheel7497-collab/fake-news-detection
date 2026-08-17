"""
DistilBERT-based Fake News Classification Model
(Faster, smaller version of BERT)
"""

import torch
import torch.nn as nn
from transformers import DistilBertModel, DistilBertTokenizer
from backend.config import Config


class BERTFakeNewsClassifier(nn.Module):
    """
    DistilBERT Transformer model for binary classification (Fake vs Real news).
    Architecture:
        DistilBERT Base -> Dropout -> Fully Connected Layer -> Output (2 classes)
    """

    def __init__(self, n_classes=Config.NUM_CLASSES, dropout_rate=0.3):
        super(BERTFakeNewsClassifier, self).__init__()
        self.bert = DistilBertModel.from_pretrained(Config.MODEL_NAME)
        self.dropout = nn.Dropout(p=dropout_rate)
        self.fc1 = nn.Linear(self.bert.config.hidden_size, 256)
        self.relu = nn.ReLU()
        self.dropout2 = nn.Dropout(p=dropout_rate)
        self.fc2 = nn.Linear(256, n_classes)

    def forward(self, input_ids, attention_mask):
        outputs = self.bert(
            input_ids=input_ids,
            attention_mask=attention_mask
        )
        # DistilBERT uses last_hidden_state - take first token ([CLS])
        cls_output = outputs.last_hidden_state[:, 0, :]

        x = self.dropout(cls_output)
        x = self.fc1(x)
        x = self.relu(x)
        x = self.dropout2(x)
        logits = self.fc2(x)

        return logits


class FakeNewsDataset(torch.utils.data.Dataset):
    def __init__(self, texts, labels, tokenizer, max_len=Config.MAX_LEN):
        self.texts = texts
        self.labels = labels
        self.tokenizer = tokenizer
        self.max_len = max_len

    def __len__(self):
        return len(self.texts)

    def __getitem__(self, idx):
        text = str(self.texts[idx])
        label = self.labels[idx]

        encoding = self.tokenizer.encode_plus(
            text,
            add_special_tokens=True,
            max_length=self.max_len,
            return_token_type_ids=False,
            padding="max_length",
            truncation=True,
            return_attention_mask=True,
            return_tensors="pt"
        )

        return {
            "text": text,
            "input_ids": encoding["input_ids"].flatten(),
            "attention_mask": encoding["attention_mask"].flatten(),
            "label": torch.tensor(label, dtype=torch.long)
        }