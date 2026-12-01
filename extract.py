from pathlib import Path
import requests
import logging
import sys
from tenacity import retry, stop_after_attempt, wait_exponential, before_sleep_log


TOWNS = ['Nairobi', 'Mombasa', 'Kisumu', 'Nakuruuuuuuuuuuuuuuu', 'Eldoret']

#APIS
GEOCODING_API = f"https://geocoding-api.open-meteo.com/v1/search"

HIST_WEATHER_API = f"https://archive-api.open-meteo.com/v1/archive"


timeout = 10

def log(log_f):
    # logging the messages
    log_dir = Path("logs")
    log_dir.mkdir(parents=True, exist_ok=True)

    log_file = log_dir / log_f

    logging.basicConfig(filename=log_file, format='%(asctime)s %(levelname)s: %(message)s', filemode='w')
    logger = logging.getLogger()
    logger.setLevel(logging.DEBUG)
    return logger

logg = log(log_f='extract.log')


@retry(stop=stop_after_attempt(4), 
       wait=wait_exponential(multiplier=1, min=1, max=4),
       before_sleep=before_sleep_log(logg, logg.warning),
       reraise=True)
def get_json(url: str, params: dict):
   
    try:
        response = requests.get(url=url, params=params, timeout=timeout)
        
        if response.status_code != 200:
                logg.warning(f"The API returned status {response.status_code}")
                sys.exit(1)
        
        try:
            data = response.json()
            city_data = {}
            if 'results' in data:
                data = data['results']
                for x in data:
                    city_data = {
                        "id": x.get("id", None),
                        "latitude": x.get("latitude", None),
                        "longitude": x.get("longitude", None)
                    }
                return city_data
            elif 'daily' in data:
                count = len(data['daily']['time'])
                return data['daily'], count
            
            elif 'generationtime_ms' in data and len(data) == 1:
                logg.error('Failed to retrieve data')
            
        except requests.exceptions.JSONDecodeError:
            logg.critical(f"Expected JSON but got: {type(response).__name__}")
            sys.exit(1)
         
    except requests.exceptions.Timeout:
        logg.warning(f"Request timed out after {timeout}s")
        sys.exit(1)
        
    except requests.exceptions.ConnectionError:
        logg.warning(f"Could not connect to API: {url}")
        sys.exit(1)
        
    
if __name__ == '__main__':
    
    #params
    params_weather = {
        "latitude" : -1.28,
        "longitude" : 36.5,
        "start_date": "2026-10-01",
        "end_date" : "2026-10-31",
        "daily" : "temperature_2m_max,temperature_2m_min,precipitation_sum,rain_sum,wind_speed_10m_max",
        "timezone":"Africa/Nairobi"
        
    }

    params_loc = {"count": 1,
                     "format": "json",
                     

    }
    
    logg.info("The pipeline has began data extraction")
    print("---------------Data Ingestion has began--------------------")
        
    town_data = []
    # for town in TOWNS:
    #     params_loc['name'] = town
    #     try: 
    #         # while using get_jaon
    #         # data = get_json(url=GEOCODING_API, params=params_loc)
    #         # town_data.append(data)
    #         # while using requests
    #         data = requests.get(url=HIST_WEATHER_API, params=params_weather)
    #         print(data.json())
    #     except Exception as e:
    #             print(f"the exception was {e}")
       
    # print(town_data)
    
    
    # data = data.json()['results']
    # for x in data:
    #     city_data = {
    #         "id": x.get("id", None),
    #         "latitude": x.get("latitude", None),
    #         "longitude": x.get("longitude", None)
    #     }
    
    # print(city_data)
    data = get_json(url=HIST_WEATHER_API, params=params_weather)
    print(data)
    
   
    
    
    