from extract import get_json, log
import sys


logging = log("transfom.log")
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
            "name" : "Nairobi",
            "count": 1,
            "format": "json"
}


#APIS
GEOCODING_API = f"https://geocoding-api.open-meteo.com/v1/search"

HIST_WEATHER_API = f"https://archive-api.open-meteo.com/v1/archive"


def trans_geo_data(data: dict):
    logging.info("Data Transformation of geological data")
    print("---------------Data Transformation of GEO data -------------------------")
    nan = float("nan")
    
    if 'results' not in data.keys():
        logging.info("The data to be transformed was rejected")
        sys.exit(1)
    
    else:
        data_dict = data['results'][0]
        loc_data = {}
        for v in range(len(data_dict)):
            loc_data['id'] = data_dict.get('id', nan)
            loc_data['latitude'] = data_dict.get('latitude', nan)
            loc_data['longitude'] = data_dict.get('longitude', nan)
            loc_data['elevation'] = data_dict.get('elevation', nan)
            loc_data['county'] = data_dict.get('admin1', nan)
            loc_data['population'] = data_dict.get('population', nan)
            loc_data['timezone'] = data_dict.get('timezone', nan)
            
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
    
    
    return weather_data
    
    
if __name__ == '__main__':
    data_loc = get_json(url=GEOCODING_API, params=params_loc)
    print(data_loc)
    
    data_hist = get_json(url=HIST_WEATHER_API, params=params_weather)
    
    geo_trans = trans_geo_data(data_loc)
    print(geo_trans)
    
    hist_trans = trans_hist_weath(data_hist)
    print(hist_trans)
        
    
        
        