
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt

from scipy.signal import welch
from obspy import read, read_inventory, UTCDateTime

def check_response_metadata(trace, inventory):
    """
    Compare waveform metadata with the metadata in a RESP Inventory.

    Parameters
    ----------
    trace : obspy.Trace
        Waveform trace.
    inventory : obspy.Inventory
        Inventory containing the assigned instrument response.

    Returns
    -------
    response_metadata : dict
        Identifiers read from the response Inventory.
    mismatches : list
        Descriptions of differences between waveform and response metadata.
    """

    response_channel = inventory[0][0][0]

    fields = {
        "network": (trace.stats.network, inventory[0].code),
        "station": (trace.stats.station, inventory[0][0].code),
        "location": (
            trace.stats.location,
            response_channel.location_code
        ),
        "channel": (trace.stats.channel, response_channel.code),
    }

    response_metadata = {
        field: values[1]
        for field, values in fields.items()
    }

    mismatches = []

    for field, (waveform_value, response_value) in fields.items():

        if waveform_value != response_value:
            mismatches.append(
                f"{field}: waveform='{waveform_value}', "
                f"RESP='{response_value}'"
            )

    return response_metadata, mismatches


def preprocess_trace(
    trace,
    remove_response=True,
    response_file=None,
    response_inventory=None,
    pre_filt=(0.005, 0.01, 20.0, 25.0),
    output="VEL"
):
    """
    Detrend a trace and optionally remove its instrument response.

    Parameters
    ----------
    trace : obspy.Trace
        Waveform trace.
    remove_response : bool
        Whether to remove the instrument response.
    response_file : Path, optional
        RESP file associated with the channel.
    response_inventory : obspy.Inventory, optional
        Previously loaded response Inventory. If not supplied, it is
        read from response_file.
    pre_filt : tuple
        Four-corner frequency pre-filter.
    output : str
        Physical output units: VEL, DISP, or ACC.

    Returns
    -------
    obspy.Trace
        Processed waveform trace.
    """

    trace = trace.copy()

    # Remove mean and linear trend.
    trace.detrend(type="demean")
    trace.detrend(type="linear")

    if remove_response:

        if response_inventory is None:

            if response_file is None:
                raise ValueError("No response file supplied.")

            response_inventory = read_inventory(
                str(response_file),
                format="RESP"
            )

        # Work on a copy so the original Inventory remains unchanged.
        response_inventory = response_inventory.copy()

        # This implementation expects one response channel per file.
        if (
            len(response_inventory.networks) != 1
            or len(response_inventory[0].stations) != 1
            or len(response_inventory[0][0].channels) != 1
        ):
            raise ValueError(
                f"Expected exactly one response channel in "
                f"{response_file}"
            )

        # Compare waveform and response metadata.
        response_metadata, mismatches = check_response_metadata(
            trace, response_inventory
        )

        # Notify the user of metadata discrepancies.
        if mismatches:

            print(f"\nWARNING: RESP metadata mismatch for {trace.id}")

            if response_file is not None:
                print(f"Response file: {response_file}")

            for mismatch in mismatches:
                print(f"  - {mismatch}")

            print("Continuing with the assigned response file.\n")

        # Remap the Inventory identifiers to match the waveform.
        # The underlying instrument response is not modified.
        response_inventory[0].code = trace.stats.network
        response_inventory[0][0].code = trace.stats.station
        response_inventory[0][0][0].location_code = trace.stats.location
        response_inventory[0][0][0].code = trace.stats.channel

        # Remove instrument response.
        trace.remove_response(
            inventory=response_inventory,
            output=output,
            pre_filt=pre_filt
        )

    return trace


def calculate_psd(
    data,
    sampling_rate,
    window_seconds=600,
    min_frequency=0.0,
    max_frequency=20.0
):
    """
    Calculate the power spectral density of a waveform segment.

    Parameters
    ----------
    data : array-like
        One-dimensional waveform samples.
    sampling_rate : float
        Sampling rate in Hz.
    window_seconds : float
        Length of each Welch segment in seconds.
    max_frequency : float or None
        Maximum frequency to return. If None, return all frequencies.

    Returns
    -------
    frequencies : ndarray
        Frequency values in Hz.
    power : ndarray
        Power spectral density.
    """

    data = np.asarray(data)

    if data.ndim != 1:
        raise ValueError("data must be a one-dimensional array.")

    if sampling_rate <= 0:
        raise ValueError("sampling_rate must be positive.")

    if len(data) < 2:
        raise ValueError("Insufficient samples for PSD calculation.")

    if window_seconds <= 0:
        raise ValueError("window_seconds must be positive.")

    if min_frequency < 0:
        raise ValueError("min_frequency cannot be negative.")

    if max_frequency is not None and max_frequency <= min_frequency:
        raise ValueError("max_frequency must exceed min_frequency.")

    if not np.all(np.isfinite(data)):
        raise ValueError("data contains NaN or infinite values.")

    
    nperseg = min(
        int(round(window_seconds * sampling_rate)),
        len(data)
    )

    if nperseg < 2:
        raise ValueError("Welch window contains fewer than two samples.")


    frequencies, power = welch(
            data,
            fs=sampling_rate,
            nperseg=nperseg,
            return_onesided=True,
            scaling="density",
            detrend=False
        )

    # frequency filtering
    mask = frequencies >= min_frequency

    if max_frequency is not None:
        mask &= frequencies <= max_frequency

    frequencies = frequencies[mask]
    power = power[mask]

    return frequencies, power