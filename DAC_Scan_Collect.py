# -*- coding: utf-8 -*-
"""
Created on Mon Jan 20 23:27:21 2025

@author: capitani
"""
import time
import logging
import init_HM
from init_HM import write_read_serial
import omnic_dde
import matplotlib.pyplot as plt
import numpy as np

# =============================================================================
# # create logger
# logger = logging.getLogger('DAC centering:')
# logger.setLevel(logging.DEBUG)
# # create file handler which logs even debug messages
# fh = logging.FileHandler('DAC_centering.log')
# fh.setLevel(logging.DEBUG)
# # create console handler with a higher log level
# ch = logging.StreamHandler()
# ch.setLevel(logging.INFO)
# # create formatter and add it to the handlers
# formatter = logging.Formatter('%(asctime)s\t%(name)s\t(%(levelname)s)\t:\t%(message)s')
# fh.setFormatter(formatter)
# ch.setFormatter(formatter)
# # add the handlers to the logger
# logger.addHandler(fh)
# logger.addHandler(ch)
# =============================================================================

t_start = time.time()

micron_step_sy = 20.
micron_step_z = 40.
step_micron_sy = 1 / micron_step_sy
step_micron_z = 1 / micron_step_z

def step_micro_converter(value, conversion_factor):     # 1 micron = 20 steps for X, Y ; 1 micron = 40 steps for Z
    if value == '': return ''
    converted_value = int(float(value) / conversion_factor)
    return converted_value


def read_position(motorNb):
    if motorNb == 6:
        conversion_factor = micron_step_z
    elif motorNb ==5 :
        conversion_factor = - micron_step_sy    #sign change since motor 5 direction is reversed
    else:
        conversion_factor = micron_step_sy
    position_step = write_read_serial(ser_motors, '?CNT' + str(motorNb))
    position_micron = step_micro_converter(position_step,conversion_factor)  
    return position_micron

def set_position(motorNb, position_micron):                # function's old name = position
    if motorNb == 6:
        conversion_factor = step_micron_z
    else:
        conversion_factor = step_micron_sy
    position_step = step_micro_converter(position_micron, conversion_factor)
    write_read_serial(ser_motors, 'PSET' + str(motorNb) + '=' + str(position_step))  # Set target position of motor "motorNb" to the value "position"
    return()

def move_to(motorNb, value, mode):                          #it moves the motor number "motorNb" to the position "value" in a relative or absolute coordinate "mode"
    if motorNb == 5:
        value = -value
    write_read_serial(ser_motors, str(mode) + str(motorNb))
    set_position(motorNb, value)
    write_read_serial(ser_motors, 'PGO' + str (motorNb))
    while write_read_serial(ser_motors, "?ASTAT") not in ["AAARRRUUU", "RRRRRRUUU"]:
        time.sleep(0.01)
    return()

def scan_grid(y_scan_size, z_scan_size, y_step, z_step):
    
    y_values = []
    z_values = []
    intensity_values = []
    
    y_points = int(y_scan_size / y_step) + 1
    z_points = int(z_scan_size / z_step) + 1
    
    #intensity_map = np.zeros((z_points, y_points))
    intensity_map = np.full((z_points, y_points), 0.00)  # Use NaN for unmeasured points

    print("Area to scan: ", y_scan_size, " x ", z_scan_size, "um^2")
    print("Step y: ", y_step, " um; Step z: ", z_step, " um")
    print("Number of points = ", y_points * z_points)

    y_start = read_position(5)  # Read current y position from the motor
    z_start = read_position(6)
    print("Start position: y=", y_start, "z=", z_start)

    move_to(5, y_start - y_scan_size / 2 - 10, "ABSOL") # we move 10 um more than needed to then move again towards the good direction to reduce backlash 
    move_to(5, y_start - y_scan_size / 2, "ABSOL") 
    move_to(6, z_start - z_scan_size / 2 - 10, "ABSOL")
    move_to(6, z_start - z_scan_size / 2, "ABSOL")

    
    y_first = read_position(5)  # Read current y position from the motor
    z_first = read_position(6)
    print("First position: y=", y_first, "z=", z_first)
    
    # Initialize plot
    plt.ion()
    fig, ax = plt.subplots()
    #img = ax.imshow(intensity_map, extent=[- (y_scan_size / 2 + y_step / 2), y_scan_size / 2 + y_step / 2, - (z_scan_size / 2 + z_step / 2), z_scan_size / 2 + z_step / 2], origin='lower', cmap='viridis', aspect='equal')
    img = ax.imshow(intensity_map, extent=[y_start - y_scan_size/2 - y_step/2, y_start + y_scan_size/2 + y_step/2, z_start - z_scan_size/2 - z_step/2, z_start + z_scan_size/2 + z_step / 2], origin='lower', cmap='viridis', aspect='equal')
    ax.set_xlabel('Y (um)')
    ax.set_ylabel('Z (um)')
    ax.set_title('2D Grid Scan')
    fig.colorbar(img, ax=ax, label='Integrated Area (arb. units)')

    #base_start = region_start = 730
    #base_end = region_end = 780
    base_start = 1000
    base_end = 1700
    region_start = 1250
    region_end = 1500

    try:
        for z in range(z_points):  # Loop for the z scan
            for y in range(y_points):  # Loop for the y scan
                y_value = read_position(5)  # Read Y position
                z_value = read_position(6)  # Read Z position
                
                y_values.append(y_value)
                z_values.append(z_value)
                
                omnic_dde.collect_sample(conversation, 'spectrum_' + str(y_value) + '_' + str(z_value)) 
                time.sleep(0.2)  # Wait a bit to ensure data is ready
                area = omnic_dde.get_peak_area(conversation, base_start, region_start, region_end, base_end)
                time.sleep(0.2)  # Short delay before next measurement
                intensity_values.append(area)
                
                # Update intensity map
                intensity_map[z, y] = area
                img.set_data(intensity_map)
                img.autoscale()
                plt.pause(0.01)  # Update the plot

                if y < y_points - 1:   #it avoids moving the motor after the last position is measured
                    move_to(5, y_step, 'RELAT')

            move_to(5, y_start - y_scan_size / 2 - 10, 'ABSOL')
            move_to(5, y_start - y_scan_size / 2, 'ABSOL')      
            if z < z_points - 1:
                move_to(6, z_step, 'RELAT')
    except Exception as e:
        print("An error occurred during the scan:", e)  
    #print(y_values)
    #print(z_values)
    #print(max_ifg_values)
    
    move_to(6, z_start, 'ABSOL')
    move_to(5, y_start, 'ABSOL')
        
    y_end = read_position(5)
    z_end = read_position(6) 
    print("Final position: y=", y_end, "z=", z_end)
    
    plt.ioff()
    plt.show()  # Display the final plot
    #plt.pause(0.1)  
    print("Scan completed.")
    print('y values: ', y_values)
    print('z values: ', z_values)
    print('intensity values: ', intensity_values)
    print('intensity map: ', intensity_map)
    
    return y_values,z_values, intensity_values, intensity_map


# =============================================================================
# MAIN
# =============================================================================

#logger.info('--- Init ---')
ser_motors = init_HM.init_motors()
app, main_w = init_HM.init_omnic()
server, conversation = omnic_dde.start()

#logger.info('--- Scan ---')
y_values,z_values, peak_values, intensity_map = scan_grid(81,60,3,3)  # scan size in um, step in um

print("Scan is over. Elapsed time = ", time.time() - t_start)

map_data = np.column_stack((y_values, z_values, peak_values))

np.savetxt(
    "CocoDAC_hBN_180nm_81x60_3um.txt",
    map_data,
    fmt="%.2e",
    header="y z intensity"
)
np.savez("CocoDAC_hBN_180nm_81x60_3um.npz", y=y_values, z=z_values, I=peak_values
         )
#exp_set = app.window(title_re='Optical Bench Setup')
#exp_set.OKButton.click()
omnic_dde.shutdown(server)
ser_motors.close()