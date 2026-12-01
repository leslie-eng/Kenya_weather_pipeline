from dotenv import load_dotenv
from pathlib import Path
from itertools import zip_longest
import psycopg2
import requests
import json
from datetime import datetime
import os
import logging
import sys
import random
from retrying import retry

load_dotenv()

TOWNS = ['Nairobi', 'Mombasa', 'Kisumu', 'Nakuru', 'Eldoret']

now = datetime.now()
formatted = now.strftime("%Y-%m-%d %H:%M:%S")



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


@retry(wait_exponential_multiplier=1000, wait_exponential_max=2000, stop_max_attempt_number=5)
def get_json(url: str, params: dict) -> dict:
    logg.info("The pipeline has began data ingestion")
    print("---------------Data Ingestion has began--------------------")
    
    try:
        response = requests.get(url=url, params=params, timeout=timeout)
        
        if response.status_code != 200:
                logg.warning(f"The API returned status {response.status_code}")
                sys.exit(1)
        
        try:
            data = response.json()
            if 'timezone' in data:
                return data
                
            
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

    params_loc = {
                    "name":"Nairobi",
                    "count": 1,
                     "format": "json",
    }
    
    # town_data = []
    # for town in TOWNS:
    #     params_loc['name'] = town
    #     town_data.append(get_json(url=GEOCODING_API, params=params_loc))
    
       
    data_loc = get_json(url=HIST_WEATHER_API, params=params_weather)
    print(data_loc)
    # try: 
    #     data = requests.get(url=GEOCODING_API, params=params_loc, timeout=timeout)
    #     print("the payload is of type:", data.json())
    
    # except Exception as e:
    #     print(f"the exception was {e}")
    
    
    def trans_geo_data(data: dict):
        logg.info("Data Transformation of geological data")
        print("---------------Data Transformation of GEO data -------------------------")
        
        if 'results' not in data.keys():
            logging.info("The data to be transformed was rejected")
            sys.exit(1)
        
        else:
            data_dict = data['results'][0]
            loc_data = {}
            for v in range(len(data_dict)):
                loc_data['id'] = data_dict.get('id', None
                loc_data['latitude'] = data_dict.get('latitude', None)
                loc_data['longitude'] = data_dict.get('longitude', None)
                loc_data['elevation'] = data_dict.get('elevation', None)
                loc_data['county'] = data_dict.get('admin1', None)
                loc_data['population'] = data_dict.get('population', None)
                loc_data['timezone'] = data_dict.get('timezone', None)
                
            return loc_data

def trans_hist_weath(data: dict):
    logging.info("Data Transformation of historical weather")
    print("----------------Data Transformation of Historical weather------------")
    daily_data = data['daily']
    hist_weather = list(daily_data)
    weather_data = list
    metric_value = []
    
    
    for metric in hist_weather:
        for key, value in daily_data.items():
            if metric == key:
                metric_value.append(value)
    
    weather_data = list(zip(*metric_value))
    
    updated_weather_data = []
    for i in range(len(weather_data)):
        dict_data = dict(zip(hist_weather, weather_data[i]))
        dict_data["city_id"] = "Nairobi"
        updated_weather_data.append(dict_data)
    
    
    return updated_weather_data
    
    
if __name__ == '__main__':
    params_weather = {
            "latitude" : -1.28,
            "longitude" : 36.5,
            "start_date": "2026-10-01",
            "end_date" : "2026-10-31",
            "daily" : "temperature_2m_max,temperature_2m_min,precipitation_sum,rain_sum,wind_speed_10m_max",
            "timezone":"Africa/Nairobi"
            
        }
    
    params_loc = {
                        "name":"Nairobi",
                        "count": 1,
                         "format": "json",
        }
    
    # data_loc = get_json(url=GEOCODING_API, params=params_loc)
    # print(data_loc)
    
    data_hist = get_json(url=HIST_WEATHER_API, params=params_weather)
    
    # geo_trans = trans_geo_data(data_loc)
    # print(geo_trans)
   
    print(trans_hist_weath(data_hist))
    
   
    
    
    