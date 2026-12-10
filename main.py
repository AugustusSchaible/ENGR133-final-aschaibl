"""
Course Number: ENGR 13300
Semester: Fall 2026

Description: main file for a rocket flight simulator. takes various inputs of vehicle design, launch site, and more, 
and outputs apogee, descent rate, and landing location. Uses .eng motor data files from thrustcurve.org to simulate flight.
    

Assignment Information:
    Assignment:     Individual Project
    Team ID:        LC2-01
    Author:         Gus Schaible, aschaibl@purdue.edu
    Date:           12/9/2026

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
from pathlib import Path
import functions

def build_rocket():  # function for overall rocket design (size, mass, motor)
    mmToIn = 1 / 25.4
    dimensions = 0

    motor_path = Path("Motors") # initialize motor .eng files folder path
    motors = list(motor_path.iterdir()) # create list of motors 
    while dimensions == 0: # iterate through dimension selection while dimensions are not finished or valid
        diameter = int(input("Enter the outer diameter of your rocket (mm): ")) 
        if diameter < 24 or diameter > 153:  # make sure diameter is within valid range 
            print("Diameter must be between 24 and 153mm!")
        else: # continue loop if diameter is valid
            compatible_motors = [
                motor for motor in motors
                if functions.read_eng(motor)[1] <= diameter
            ]
            if not compatible_motors:
                print(f"No motors fit a {diameter} mm rocket body. Enter a larger diameter.")
                continue
            length = int(input("Enter the length of your rocket (in): ")) 
            if length < 4 * mmToIn * diameter or length > diameter * mmToIn * 50: # make sure rocket has a fineness ratio greater than 4:1 (per NAR)
                print("Length:diameter ratio must be between 4 and 50!")
            else: 
                print(f"Select your motor (1-{len(compatible_motors)}): ")
                for i, motor in enumerate(compatible_motors, start=1):
                    print(f"{i}. {motor.stem} ({functions.read_eng(motor)[1]}mm)")
                motor_num = int(input("")) # prompt user to select motor 
                if motor_num > 0 and motor_num <= len(compatible_motors):
                    motor = compatible_motors[motor_num - 1]
                    dimensions = 1 # end dimension selection loop
    density = 1.82 #g/cm3, rocket fiberglass avg density
    body_volume = np.pi * (length/(10 * mmToIn)) * ((diameter/10)**2 - ((diameter - 3.4)/10)**2) / 4 # calculate solid volume of body
    mass =  ((body_volume * density / 1000)+functions.read_eng(motor)[3]) # calculate mass of body plus motor mass in kg (SI units)
    print(f"Rocket mass: {2.205 * mass} lb") # print motor mass in lbs
    #print(motor)
    return [length, diameter, motor, mass] # return values as an array


def main():
    [length, diameter, motor, mass] = build_rocket() # initialize rocket values 
    ts = float(input("Enter a timestep (s): ")) # prompt user for timestep for apogee prediction loop (defaults to .1s)
    spentMass = functions.read_eng(motor)[4] # initialize spent mass of motor
    [apogee, _, flight_data] = functions.predict_apogee(length, diameter, motor, mass, spentMass, ts) # get apogee
    functions.plot_flight_profile(flight_data)
    modelDescent = str(input("Model descent and landing? (y/n): ")) # ask user if they want to model descent
    if modelDescent == 'y': 
        chuteDiameter = int((input("Enter parachute diameter (in): "))) / 39.37 # convert in to m 
        cd = float(input("Enter chute Cd: ")) # prompt user for drag coefficient of parachute
        #ts = float(input("Enter timestep (s): "))
        functions.model_descent(apogee, chuteDiameter, cd, mass + spentMass - functions.read_eng(motor)[3]) # model descent given these values



if __name__ == "__main__":
    main()
