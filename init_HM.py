# -*- coding: utf-8 -*-
"""
Created on Thu Dec 10 16:58:21 2020

@author: capitani
"""

from pywinauto.application import Application
from pywinauto import application, findwindows
import seabreeze.spectrometers as sb
import serial.tools.list_ports
import serial
import time
import logging
import sys
import omnic_dde

# create logger
logger = logging.getLogger('autoHM:')
logger.setLevel(logging.DEBUG)
# create file handler which logs even debug messages
fh = logging.FileHandler('AutoHM.log')
fh.setLevel(logging.DEBUG)
# create console handler with a higher log level
ch = logging.StreamHandler()
ch.setLevel(logging.INFO)
# create formatter and add it to the handlers
formatter = logging.Formatter('%(asctime)s\t%(name)s\t(%(levelname)s)\t:\t%(message)s')
fh.setFormatter(formatter)
ch.setFormatter(formatter)
# add the handlers to the logger
logger.addHandler(fh)
logger.addHandler(ch)

logger.info('--- Init ---')


def init_omnic():
    try:
        app = Application().connect(path=r"C:\Program Files (x86)\omnic\omnic32.exe")
        main_win = app.window(title='OMNIC - [Window1]')
        print("Omnic is open")
        
    except application.ProcessNotFoundError:
        print("Omnic is not open. Opening")
        app = Application().start(r"C:\Program Files (x86)\omnic\omnic32.exe")
        main_win = app.window(title='OMNIC - [Window1]') 
        time.sleep(12)
    
# =============================================================================
#     try:
#         main_win.menu_select("Collect->Experiment Setup...")
#         exp_set = app.window(title_re='Experiment Setup')
#     
#     except Exception as error:
#         print('Exception occured: ', error)
#         pass
# =============================================================================
    
    #omnic_dde.start()
    return app, main_win


def init_ocean_optics():
    try :
        devices = sb.list_devices()  # connected devices
        spec = sb.Spectrometer(devices[0])  # We will use the first spectrometer found 
    except :
        print("Check if the Ocean Optics HR4000 spectrometer is connected and not used by another program.")
    
    time_ms=100
    spec.integration_time_micros(time_ms*1000)
    return spec


def write_read_serial(ser, command): #works for PACE500 and PS90
    
    #ser.reset_input_buffer()
    ser.write(bytes(command + '\r\n', 'UTF-8'))
    #print("command sent: ", (command + '\r\n'))
    #time.sleep(0.3)                                     # waiting for a response
    #print('buffer =', ser.inWaiting())   #check the input buffer
    out = ''
    resp = []
    #i=0
    t1 = time.time()
    t2 = time.time()-t1
    
    while True and t2 < 0.3: # check if in 0.3 seconds the buffer get filled 
        #time.sleep(0.01)
        #i+=1
        t2 = time.time()-t1
        if ser.inWaiting() > 0:
            #print('buffer2 =', ser.inWaiting()) 
            #print('buffer3 =', ser.inWaiting())
            #print("time passed =  ", t2)
            out = str(ser.read_until(b'\r' or b'\n'))
            #print('Out = ', out)
            if '\\r' in out:
                resp = out[2:-3]
                #print('motors reply: response is ', resp)
                #print("length of resp: ", len(resp))
            else:
                resp = out.split(" ")[1]
                resp = resp[0:-5]
                print('Pace5000 reply: response is ', resp,'\n')
            break
        #else:
            #print("buffer empty", t2)            
    return resp


def init_motors():
    logger.info('Searching for PS90 ...')
    
    global ports
    ports = serial.tools.list_ports.comports()  # List all the COM ports available
    
    for p in ports:
        logger.debug('\tChecking ...' + p.device)
        try:
            ser_motors = serial.Serial(p.device,
                                baudrate=9600,
                                stopbits=serial.STOPBITS_ONE,
                                bytesize=serial.EIGHTBITS)
            if ser_motors.isOpen():
                print(f"Port {p.device} is already open. Closing it first.")
                ser_motors.close()  # Close the port if it's open
            ser_motors.open()
            query_len = len(write_read_serial(ser_motors, '?ASTAT'))
            if query_len == 9:
                logger.debug('\tPS90 found at ' + p.device)
                logger.info('\tConnected to ' + p.device + '.')
                break
            else:
                logger.debug('\t...attempting to connect to ' + p.device + ': failed')
        except:
            logger.error('*** Connection error. Make sure USB cable is connected.')
            sys.exit()

    # Now we set up the motors' coordinate type, we turn them on and initialize them      
    coord_absolute = ('ABSOL1', 'ABSOL2', 'ABSOL3','ABSOL4', 'ABSOL5', 'ABSOL6')
    coord_relative = ('RELAT1', 'RELAT2', 'RELAT3', 'RELAT4', 'RELAT5', 'RELAT6')
    motors_on = ('MON1', 'MON2', 'MON3', 'MON4', 'MON5', 'MON6')
    i=1
    for coord, mot in zip(coord_absolute, motors_on):
        write_read_serial(ser_motors, coord)
        write_read_serial(ser_motors, mot)
        write_read_serial(ser_motors, 'INIT'+ str(i))
        i+=1
    
    return ser_motors
    
    
    
def init_pace5000():
    for p in ports:  # Loop over available ports
        logger.info('looking for Pace500', p.device)
        print("Checking port:", p)
        if 'USB' and 'Serial' in str(p):        #this is to match the USB-to-Serial adapter
            try:
                ser_pace=serial.Serial(p.device)
                if ser_pace.isOpen():
                    ser_pace.close()
                ser_pace.open()
                rep = len(write_read_serial(ser_pace, ':SOUR:PRES?'))  # Query something to the device
                print('response length= ', rep)
    
                if rep > 1 and ser_pace.isOpen(): 
                    print('Good port found \n')
                    return ser_pace
                else:
                    print('not the good port')                
            except:
                print("could not open the COM  port, please restart the computer")


    try :
        ser_pace.reset_input_buffer() #make sure that there is the good device connected to the adapter
    except Exception:
        print('GE Pace 5000 not found. Make sure RS232 cable is connected.\n Please restart.')


