'''
LOBSTER PARAMETERS (python dictionary)

This document is intended to be filled out by the user...

more information to be added as it develops.

Authors: Nico V and Jess S

'''

PARAMETERS = {

    # General workflow settings
    "general": {
        "project_name": "LOBSTER",
        "output_directory": None,
        "overwrite": False,
    },

    "filepaths": {
        "lobster_directory" : "/Users/nico/Documents/UCSB/research/LOBSTER",
        "dataset_name"      : "PacificOrca",
        "data_directory"    : "/Users/nico/Documents/UCSB/research/ORCA/DemoORCA",
        "resp_directory"    : "/Users/nico/Documents/UCSB/research/ORCA/PacORCA_database/RESP",
        "metadata_file"     : "/Users/nico/Documents/UCSB/research/ORCA/PacORCA_database/ORCAdb.csv",
        "psd_output"        : "/Users/nico/Documents/UCSB/research/LOBSTER/output/hdf5_files"
    },

    "psd": {
        "remove_response"   : True,
        "detrend_window"    : True,
        "window_length"     : 10,
        "min_frequency"     : 0.005,
        "max_frequency"     : 10.0,
        "response_output"   : "VEL",
        

    },

    "conventions": {
        "CH0"   : "BH1",
        "CH1"   : "BH2",
        "CH2"   : "BHZ",
        "CH3"   : "BDH",

        

    }

}

'''
It is assumed that the station and channel names will be accessible via the data repo and metadata file. 
Unsure whether that info should be passed through here or not...
'''
