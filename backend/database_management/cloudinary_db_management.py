import cloudinary
import cloudinary.uploader
from dotenv import load_dotenv
import os, io, requests

load_dotenv()

CLOUDINARY_FOLDER_NAME = os.getenv("CLOUDINARY_FOLDER_NAME")
CLOUDINARY_CLOUD_NAME = os.getenv("CLOUDINARY_CLOUD_NAME")
CLOUDINARY_API_KEY = os.getenv("CLOUDINARY_API_KEY")
CLOUDINARY_API_SECRET = os.getenv("CLOUDINARY_API_SECRET")

cloudinary.config(
    cloud_name=CLOUDINARY_CLOUD_NAME,
    api_key=CLOUDINARY_API_KEY,
    api_secret=CLOUDINARY_API_SECRET
)

def upload_image_to_cloudinary(pil_image):
    """
    Uploads a PIL image directly to Cloudinary
    without saving to disk.
    """
    try:
        buffer = io.BytesIO()
        pil_image.save(buffer, format="PNG")
        buffer.seek(0)

        response = cloudinary.uploader.upload(
            buffer,
            folder=CLOUDINARY_FOLDER_NAME,
            resource_type="image"
        )

        return response["secure_url"]

    except Exception as e:
        print(f"Error uploading to Cloudinary: {e}")
        return None


def retrieve_image_from_cloudinary(url):
    """
    Retrieves an image from Cloudinary by URL.
    """
    try:
        response = requests.get(url)
        if response.status_code == 200:
            return response.content
        else:
            print(f"Error retrieving image: {response.status_code}")
            return None
    except Exception as e:
        print(f"Error retrieving image from Cloudinary: {e}")
        return None