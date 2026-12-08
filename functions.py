"""
Course Number: ENGR 13300
Semester: Fall 2026

Description: Functions helper document for main.py. Contains functions to read .eng files to useful values;
calculate drag, acceleration, apogee, and descent; and request weather data from OpenMeteo's web API.
    

Assignment Information:
    Assignment:     Individual Project
    Team ID:        LC2-01
    Author:         Gus Schaible, aschaibl@purdue.edu
    Date:           

Contributors:
    Gus Schaible, aschaibl@purdue.edu
    My contributor(s) helped me:
    [x] understand the assignment expectations without
        telling me how they will approach it.
    [x] understand different ways to think about a solution
        without helping me plan my solution.
    [x] think through the meaning of a specific error or
        bug present in my code without looking at my code.
    Note that if you helped somebody else with their code, you
    have to list that person as a contributor here as well.

Academic Integrity Statement:
    I have not used source code obtained from any unauthorized
    source, either modified or unmodified; nor have I provided
    another student access to my code.  The project I am
    submitting is my own original work.
"""

import numpy as np 
import pandas as pd
import requests
import math

r2d = 180 / np.pi
d2r = np.pi / 180
r_earth = 6371000

def read_eng(eng): # function to read motor .eng files from thrustCurve.org
    ThrustCurve = pd.read_table(eng, sep=' ', skipinitialspace=True, skiprows=2, header=None) # initialize pandas df with only thrust curve data (no header)
    #print(ThrustCurve)
    engineProperties = pd.read_table(eng, sep=' ', skipinitialspace=True, skiprows=1, nrows=1, header=None) # initialize pandas df with only motor properties
    #print(engineProperties)
    engineName = engineProperties.loc[0,0] 
    #print(engineName)
    spentMass = engineProperties.loc[0,4]
    loadedMass = engineProperties.loc[0,5]
    diameter = engineProperties.loc[0,1]
    #print(loadedMass)
    return [engineName, diameter, ThrustCurve, loadedMass, spentMass] # return all values as an array

def calculate_drag(length, velocity, diameter, alt):  # function to calculate drag for ascent simulation
    cd = 0.00615 * length + 0.231125  # cd estimated regression function based on OpenRocket models
    if velocity > 343:  # speed of sound at MSL: 343 m/s
            cd += .5 # drag is much higher at supersonic speeds
    drag = cd * 1.225 * np.exp(-1 * alt / 8500) * (velocity**2)/ 2 * ((diameter/2000)**2)*np.pi # calculate drag using altitude, velocity, diameter, and cd
    
    return drag

def calculate_accel(mass, thrust, drag):  # function to calculate acceleration for ascent simulation
    a = (thrust-drag-9.81*mass) / mass # acceleration = thrust - drag - gravity / mass  (Fnet/M)
    return a

def predict_apogee(length, diameter, motor, mass, spent_mass, ts=.1): # function to predict apogee with other functions defined here
    reached_apogee = 0 # checker variable, 0 = false 
    v = 0
    t = 0
    apogee = 0
    burnout = 0
    thrustCurve = read_eng(motor)[2] # define thrustcurve
    while reached_apogee == 0:  # while rocket has not reached apogee 
        if t < np.max(thrustCurve.iloc[:,0]):  # if current time < burntime, motor is still producing thrust
            thrust_idx = np.abs(thrustCurve.iloc[:,0] - t).argmin() # thrust curve is data points, not a function. find closest listed time point
            thrust = thrustCurve.iloc[thrust_idx,1] # set thrust = thrust at closest time point 
            #print(thrust_idx)
            #print(thrust)
        if t > np.max(thrustCurve.iloc[:,0]) and burnout == 0: # only run once, when time is greater than motor burn time
            print(f"Burnout: v = {v} m/s, h = {apogee} m") # print burnout velocity (usually max velocity) and height at burnout (apogee is a running total)
            burnout = 1
        mass = mass - ts * (mass-spent_mass)/np.max(thrustCurve.iloc[:,0]) # subtract burning motor mass from rocket total mass
        drag = calculate_drag(length, v, diameter, apogee) # calculate drag on rocket
        a = calculate_accel(mass, thrust, drag) # calculate total acceleration of rocket
        vt = v # temp. velocity variable
        v = v+a*ts # velocity = initialVelocity + acceleration * deltatime
        if v > vt: # set max velocity to current velocity if greater than last run's velocity
            vmax = v
        apogee += ((v+vt)/2) * ts # deltay = velocityavg * deltatime
        if v < 0 and t > np.max(thrustCurve.iloc[:,0]): # only if velocity is zero and motor has burned out, initiate apogee logic
            reached_apogee = 1
            print("Apogee reached!")
            print(f'Flight time: {t:.2f} s') 
            print(f'Apogee: {apogee} m')
            print(f'Max velocity: Mach {vmax / 343:.2f}') # print max mach number 
        t+=ts
    return [apogee, ts] # return values for main function

def model_descent(apogee, chute_diameter, cd, mass, ts=10):  # function to model descent of rocket given parachute and rocket details
    v = 0 # initialize variables
    alt = apogee 
    t = 0
    xDirection = ''
    yDirection = ''
    xPosition = 0 
    yPosition = 0
    latitude = float(input("Enter launch site latitude: ")) # prompt user for launch site location for weather and landing location calculations
    longitude = float(input("Enter launch site longitude: "))
    while alt > 0: # only run while rocket is still in the air
        alt = alt - v * ts  # deltay = v * deltatime
        v = np.sqrt(2*mass*9.81 / ((1.225) * cd * np.pi * (chute_diameter/2)**2)) # descent rate velocity equation based on parachute 
        t +=ts 
        [windSpeed, windDirection, _, _] = get_weather(alt, latitude, longitude) # get weather at launch site, at altitude
        windX = windSpeed * math.cos(d2r * (270 - windDirection)) # define wind X magnitude (E/W), adjust for OpenMeteo direction definitions
        windY = windSpeed * math.sin(d2r * (270 - windDirection)) # define wind Y magnitude (N/S), adjust for OpenMeteo direction definitions
        xPosition += ts * windX # update x and y positions based on wind magnitudes
        yPosition += ts * windY
    print(f'Ground hit velocity/Descent rate: {v} m/s')
    print(f'Time to landing: {t} s')
    if xPosition < 0:  # define landing site direction from launch site
        xDirection = "W"
    else: 
        xDirection = 'E'
    if yPosition < 0: 
        yDirection = 'S'
    else: 
        yDirection = 'N'
    distance = math.sqrt(xPosition ** 2 + yPosition **2)
    new_latitude  = latitude  + (yPosition / r_earth) * (r2d); # calculate new latitude and longitude based on distance from launch site
    new_longitude = longitude + (xPosition / r_earth) * (r2d) / math.cos(latitude * d2r);
    print(f'Approximate landing position: {yPosition:.0f} m {yDirection}, {xPosition:.0f} m {xDirection} from launch site, total distance = {distance:.0f} m') # print landing distance
    print(f'Approximate coordinates: {new_latitude}° N, {new_longitude}° W') # print landing coordinates

def altitude_to_hpa(altitude_msl_m: float) -> float: # function to convert altitudes to pressure values for OpenMeteo API request
    SUPPORTED_HPA = [1000, 975, 950, 925, 900, 850, 800, 700, 600, 500, 400, 300, 250, 200, 150, 100, 70, 50, 30] # OpenMeteo only supports certain pressures 
    # Estimate pressure from altitude using the ISA model (up to 20 km)
    if altitude_msl_m <= 11000: 
        target_p = 1013.25 * (1 - (0.0065 * altitude_msl_m) / 288.15) ** 5.25588 # actual pressure at altitude
    else: 
        p_11km = 226.321
        target_p = p_11km * math.exp(-9.80665 * (altitude_msl_m - 11000) / (287.05 * 216.65)) # actual pressure at altitude
    return min(SUPPORTED_HPA, key=lambda p: abs(p - target_p)) # snap actual pressure to closest pressure supported by OpenMeteo

def get_weather(altitude, latitude, longitude):  # function to request weather data from the OpenMeteo API 
    url = "https://api.open-meteo.com/v1/forecast" # OpenMeteo api URL 
    pressure = str(altitude_to_hpa(altitude)) # define pressure to pass to OpenMeteo
    speedCheck = "wind_speed_"+ "".join([pressure, 'hPa']) # key to request wind speed from OpenMeteo
    directionCheck = "wind_direction_" + "".join([pressure, 'hPa']) # key to request wind direction from OpenMeteo (in degrees)
    params = {
        "latitude": latitude,  
        "longitude": longitude,
        "current": [speedCheck, directionCheck], # 0 = north, 90 = east, 180 = south, 270 = west, current data
        "hourly": ["temperature_2m", "precipitation"], # hourly data
        "temperature_unit": "fahrenheit",
        "wind_speed_unit": "ms", # set wind speed to SI units
        "timezone": "auto", 
    }
    
    response = requests.get(url, params=params) # load API response into a variable 
    data = response.json() # decode API response from json
    windSpeed = data["current"][speedCheck] # load wind speed data into variable
    windDirection = data["current"][directionCheck] # load wind direction data into variable
    # Direction the wind is BLOWING TOWARD (+X = East, +Y = North)
    #print(speedCheck)
    return [windSpeed, windDirection, latitude, longitude] # return all values as array