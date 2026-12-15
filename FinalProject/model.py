import random  # Used to pick a random recycling fact for the predicted waste type
from keras.models import load_model  # Loads the trained Keras image classification model
from PIL import Image, ImageOps  # Opens, resizes, and crops input images
import numpy as np  # Handles image arrays, normalization, and prediction output

np.set_printoptions(suppress=True)  # Prevents scientific notation (e.g., 1e-05) in NumPy output

# Load the trained model once at startup so predictions stay fast
model = load_model("keras_Model.h5", compile=False)

# Read class labels from labels.txt and strip leading index numbers (e.g., "0 Plastic" -> "Plastic")
with open("labels.txt", "r", encoding="utf-8") as f:
    class_names = []  # Stores clean waste category names in label order
    for line in f:
        cleaned = line.strip()  # Removes leading/trailing spaces and newline characters
        if cleaned:
            parts = cleaned.split(" ", 1)  # Splits "0 Plastic" into ["0", "Plastic"]
            class_names.append(parts[1].strip() if len(parts) > 1 else cleaned)

# Maps each predicted waste class to its recommended disposal bin
DESTINATIONS = {
    "Plastic": "Blue Recycling Bin (Plastic)",
    "Paper": "Paper Recycling Bin",
    "Cardboard": "Paper Recycling Bin",
    "Glass": "Glass Recycling Container",
    "Metal": "Metal / Can Recycling Bin",
    "Organic": "Compost / Organic Waste Bin",
    "Trash": "General Waste Bin",
}

# Maps each waste class to a list of educational facts
FACTS = {
    "Plastic": [
        "Recycling one plastic bottle saves enough energy to power a 60W bulb for several hours.",
        "Plastic can take hundreds of years to break down in landfills.",
    ],
    "Paper": [
        "Recycling paper uses significantly less water and energy than making new paper from pulp.",
        "Paper fibers can typically be recycled around 5 to 7 times before becoming too short.",
    ],
    "Cardboard": [
        "Flattening cardboard boxes saves space in recycling bins and collection trucks.",
        "Recycled cardboard is widely used to make new packaging and boxes.",
    ],
    "Glass": [
        "Glass can be recycled endlessly without losing quality or purity.",
        "Recycling glass reduces the raw materials and furnace energy needed for new glass.",
    ],
    "Metal": [
        "Recycling aluminum saves up to 95% of the energy required to make it from raw ore.",
        "A recycled aluminum can can return to store shelves in about 60 days.",
    ],
    "Organic": [
        "Composting food and garden waste prevents methane emissions in landfills.",
        "Compost enriches soil and helps retain moisture.",
    ],
}

# Fallback facts used if a predicted class is not listed in FACTS
DEFAULT_FACTS = [
    "Sorting waste correctly at the source makes recycling much cleaner and more effective.",
    "Checking local recycling rules helps avoid contaminating good recyclable materials.",
]


def predict_waste(image_path: str) -> dict:
    # Create a batch of 1 image sized 224x224 with 3 RGB color channels
    data = np.ndarray(shape=(1, 224, 224, 3), dtype=np.float32)

    image = Image.open(image_path).convert("RGB")  # Open image and ensure 3 RGB channels
    size = (224, 224)  # Target dimensions expected by the Teachable Machine model
    image = ImageOps.fit(image, size, Image.Resampling.LANCZOS)  # Resize and center-crop cleanly

    image_array = np.asarray(image)  # Convert PIL image to a NumPy array
    normalized_image_array = (image_array.astype(np.float32) / 127.5) - 1  # Scale pixel values to [-1, 1]
    data[0] = normalized_image_array  # Insert the preprocessed image into the batch array

    prediction = model.predict(data, verbose=0)  # Run inference without verbose progress logs
    index = int(np.argmax(prediction))  # Get the index with the highest probability score
    waste_type = class_names[index] if index < len(class_names) else f"Class {index}"  # Resolve label name
    confidence_score = float(prediction[0][index])  # Extract confidence probability (0.0 to 1.0)

    destination = DESTINATIONS.get(waste_type, "Check local waste sorting guidelines")  # Look up bin info
    fact_pool = FACTS.get(waste_type, DEFAULT_FACTS)  # Choose matching fact list or fallback list
    fact = random.choice(fact_pool)  # Pick one random fact to return

    # Return structured dictionary expected by the !scan command in the bot
    return {
        "waste_type": waste_type,
        "confidence": confidence_score,
        "destination": destination,
        "fact": fact,
    }
