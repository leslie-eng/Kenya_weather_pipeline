from extract import log



TEMP_AVG = (max + min) / 2
IS_RAINY_DAY = 0


logg = log("transform.log")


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