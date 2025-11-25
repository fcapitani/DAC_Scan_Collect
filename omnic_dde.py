# -*- coding: utf-8 -*-
"""
Created on Wed Jan 29 15:31:15 2025

@author: SMIS-ADM
"""

import win32ui
import time
import dde
 
def start():
    server = dde.CreateServer()
    server.Create("Om")
    print("DDE Server started")
    conversation = dde.CreateConversation(server)
    conversation.ConnectTo("OMNIC", "Spectra")
    print("DDE conversation created")
    return server, conversation

def bench_setup(conversation):
    print('Polling BenchSetup...')
    conversation.Exec("[BenchSetup Polling]")
    print('Done') 

def get_max_ifg(conversation):
    reply = conversation.Request("Collect Status")
    max_ifg = float((reply.split(',')[-1]))
    #print("max ifg is: ", max_ifg)
    return max_ifg

def compare_max_ifg(max_ifg_old, max_ifg, threshold):
    if max_ifg_old * threshold < max_ifg < max_ifg_old * threshold:
        pass
    else:
        #here should go the code tho find the nex maximum
        print("Warning: peak to peak value changed")
        
def collect_sample(conversation, title):
    num_scans = int(conversation.Request("Collect NumScans").split('.')[0])  
    print(num_scans)
    conversation.Exec('[Invoke CollectSample "%s" Auto Polling]' % title)
    print("Data collection started")
    i=1
    while i < num_scans*2:
        current_scan_num = int((conversation.Request("Collect Status").split(',')[0]))
        #print(i)
        #print("Scan n. ", current_scan_num)
        if  current_scan_num != num_scans:
            time.sleep(1.)
            i+=1
        else:
            print("Data collection over")
            break

    #return conversation

def get_peak_area(conversation, base_start, region_start, base_end, region_end):
    command_area = '[CorrectedPeakArea %s %s %s %s]' % (str(base_start), str(region_start), str(base_end), str(region_end))
    print('Calculating area with command:', command_area)
    conversation.Exec(command_area)
    area = conversation.Request("Display Area")
    area = round(float(area),2)
    print(command_area, '=', area)
    return area
    
def shutdown(server):   
    server.Shutdown()
    print('DDE server shut down')
    return
