import os
import requests
from dotenv import load_dotenv

load_dotenv()

def geocode(address):
    """
    Convert an address into geographic coordinates (latitude and longitude) 
    using the Google Maps Geocoding API.
    
    Args:
        address (str): The address or location to geocode.
        
    Returns:
        dict: A dictionary containing 'lat' and 'lng', or None if not found.
    """
    api_key = os.getenv("GOOGLE_MAPS_API_KEY")
    if not api_key:
        print("Error: GOOGLE_MAPS_API_KEY not found in environment variables.")
        return None

    base_url = "https://maps.googleapis.com/maps/api/geocode/json"
    params = {
        "address": address,
        "key": api_key
    }

    try:
        response = requests.get(base_url, params=params)
        response.raise_for_status()
        data = response.json()

        if data["status"] == "OK":
            location = data["results"][0]["geometry"]["location"]
            return {
                "lat": location["lat"],
                "lng": location["lng"]
            }
        else:
            print(f"Geocoding failed for '{address}': {data['status']}")
            return None

    except Exception as e:
        print(f"An error occurred during geocoding: {e}")
        return None

if __name__ == "__main__":
    # Example usage
    test_address = "Kuala Lumpur, Malaysia"
    result = geocode(test_address)
    print(f"Coordinates for {test_address}: {result}")
