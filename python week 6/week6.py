import requests
import os
from urllib.parse import urlparse
import hashlib
from typing import List, Set
import mimetypes
from datetime import datetime

def calculate_file_hash(filepath: str) -> str:
    """Calculate SHA-256 hash of a file to check for duplicates."""
    sha256 = hashlib.sha256()
    with open(filepath, 'rb') as f:
        for chunk in iter(lambda: f.read(4096), b""):
            sha256.update(chunk)
    return sha256.hexdigest()

def is_valid_image_content_type(content_type: str) -> bool:
    """Check if the content type is a valid image type."""
    valid_types = {'image/jpeg', 'image/png', 'image/gif', 'image/bmp', 'image/webp'}
    return content_type in valid_types

def get_safe_filename(url: str, content_type: str) -> str:
    """Generate a safe filename from URL or content type."""
    parsed_url = urlparse(url)
    filename = os.path.basename(parsed_url.path)
    
    # If no filename, generate one using timestamp and extension
    if not filename or not '.' in filename:
        extension = mimetypes.guess_extension(content_type) or '.jpg'
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"image_{timestamp}{extension}"
    
    # Sanitize filename to prevent path traversal
    return os.path.basename(filename)

def fetch_images(urls: List[str], max_file_size: int = 10_000_000) -> None:
    """Fetch multiple images with safety checks and duplicate prevention."""
    print("Welcome to the Ubuntu Image Fetcher")
    print("A tool for mindfully collecting images from the web\n")
    
    # Create directory if it doesn't exist
    os.makedirs("Fetched_Images", exist_ok=True)
    
    # Track existing file hashes to prevent duplicates
    existing_hashes: Set[str] = set()
    
    # Load existing hashes from previously downloaded files
    for filename in os.listdir("Fetched_Images"):
        filepath = os.path.join("Fetched_Images", filename)
        if os.path.isfile(filepath):
            try:
                existing_hashes.add(calculate_file_hash(filepath))
            except Exception:
                continue
    
    successful = 0
    for url in urls:
        try:
            # Send HEAD request to check headers before downloading
            head_response = requests.head(url, timeout=5, allow_redirects=True)
            head_response.raise_for_status()
            
            # Check important headers
            content_type = head_response.headers.get('Content-Type', '')
            content_length = int(head_response.headers.get('Content-Length', 0))
            
            # Safety checks
            if not is_valid_image_content_type(content_type):
                print(f"✗ Skipped {url}: Invalid content type ({content_type})")
                continue
                
            if content_length > max_file_size:
                print(f"✗ Skipped {url}: File too large ({content_length} bytes)")
                continue
            
            # Download the image
            response = requests.get(url, timeout=10, stream=True)
            response.raise_for_status()
            
            # Calculate hash of downloaded content
            temp_hash = hashlib.sha256(response.content).hexdigest()
            if temp_hash in existing_hashes:
                print(f"✗ Skipped {url}: Duplicate image detected")
                continue
                
            # Generate safe filename
            filename = get_safe_filename(url, content_type)
            filepath = os.path.join("Fetched_Images", filename)
            
            # Save the image
            with open(filepath, 'wb') as f:
                f.write(response.content)
                
            # Add hash to set
            existing_hashes.add(temp_hash)
            
            print(f"✓ Successfully fetched: {filename}")
            print(f"✓ Image saved to {filepath}")
            successful += 1
            
        except requests.exceptions.RequestException as e:
            print(f"✗ Connection error for {url}: {e}")
        except Exception as e:
            print(f"✗ An error occurred for {url}: {e}")
    
    print(f"\nSummary: {successful}/{len(urls)} images successfully fetched")
    print("Connection strengthened. Community enriched.")

def main():
    """Main function to handle user input and initiate image fetching."""
    print("Enter image URLs (one per line, press Enter twice to finish):")
    urls = []
    while True:
        url = input().strip()
        if url == "":
            if urls:  # If we have URLs, break on empty line
                break
            continue
        if url.startswith(('http://', 'https://')):
            urls.append(url)
        else:
            print(f"✗ Invalid URL {url}: Must start with http:// or https://")
    
    if urls:
        fetch_images(urls)
    else:
        print("No valid URLs provided. Exiting.")

if __name__ == "__main__":
    main()