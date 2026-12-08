
from pathlib import Path
import h5py
import numpy as np
from loguru import logger


def create_hdf5(filepath, overwrite=False):
    """
    Create a new LOBSTER HDF5 archive.
    """

    filepath = Path(filepath)
    filepath.parent.mkdir(parents=True, exist_ok=True)

    if filepath.exists() and not overwrite:
        raise FileExistsError(f"{filepath} already exists.")

    with h5py.File(filepath, "w") as h5:

        # Archive metadata
        # unsure if this is necessary, can be removed in a future state
        h5.attrs["schema_version"] = "1.0"
        h5.attrs["lobster_version"] = "0.1.0"

        # Main metadata group
        # h5.create_group("metadata")

    logger.info(f"Created HDF5 archive: {filepath}")


def open_hdf5(filepath, mode="r"):
    """
    Open an existing HDF5 archive.

    Modes:
        'r'  : Read only
        'r+' : Read and write
        'a'  : Read and write; create if missing
    """

    filepath = Path(filepath)

    if not filepath.exists() and mode == "r":
        raise FileNotFoundError(filepath)

    logger.info(f"{filepath.name} is now OPEN.")
    return h5py.File(filepath, mode)


def close_hdf5(h5):
    """
    Close an open HDF5 archive.
    """

    if h5 is not None and h5.id.valid:
        name = Path(h5.filename).name
        h5.close()
        logger.info(f"{name} is now CLOSED.")



def create_daily_group(h5, station, channel, date, overwrite=False):
    """
    Create the station/channel/day hierarchy and its
    standard subgroups.
    """

    # format date into usable group name (will be entered as UTCDateTime object)
    date_str = date.strftime("%Y-%m-%d")

    group_path = f"{station}/{channel}/{date_str}"

    if group_path in h5:
        if overwrite:
            logger.warning(f"{group_path} already exists. Overwriting.")
            del h5[group_path]
        else:
            raise ValueError(f"{group_path} already exists.")

    day = h5.create_group(group_path)

    # Daily metadata
    day.attrs["station"] = station
    day.attrs["channel"] = channel
    day.attrs["date_utc"] = str(date)
    day.attrs["time_reference"] = "UTC"

    # Data products
    day.create_group("psd")
    day.create_group("statistics")
    day.create_group("quality")
    day.create_group("raw_data")

    logger.info(f"New group for {group_path} has been created.")

    return day


def write_daily_psd(
    day,
    frequency,
    hourly_median,
    timestamps,
    hourly_mean=None,
    hourly_std=None,
    psd_units="",
):
    """
    Write daily PSD products.
    Expects a median (already) constructed per hour from sliding window stacks.
    Each psd will have a time marker, freq, and psd

    note to self: does each hour need the freqs for a psd? sounds like a lot of bloat...


    Expected dimensions:
        frequency:       (N_freq,)
        hourly median PSD:     (N_freq)

    dec 3 2026 note: shouldnt expect 24 hourly PSDs in case they cannot be calculated.
    each PSD should have a marker for what hour it is for, as a UTCDateTime string. 
    this will allow for easier parsing later in analysis.
    """

    # save frequency once instead of multiple times
    frequency = np.asarray(frequency, dtype=float)

    # median constructed from windows within the hour
    hourly_median = np.asarray(hourly_median, dtype=float)
    

    psd = day["psd"]
    stats = day["statistics"]

    # save the frequencies used for the psd 
    psd.create_dataset("frequency", data=frequency)

    # 24 x N_freq array
    psd.create_dataset(
        "hourly_median",
        data=hourly_median,
        compression="gzip",
        compression_opts=6

    )

    # string_dtype = h5py.string_dtype(encoding='utf-8')
    psd.create_dataset("timestamps",
                        data=timestamps.astype(object),
                        dtype=h5py.string_dtype(encoding='utf-8'))

    if hourly_mean is not None:
        psd.create_dataset(
            "hourly_mean",
            data=np.asarray(hourly_mean, dtype=float),
            compression="gzip",
        )

    if hourly_std is not None:
        psd.create_dataset(
            "hourly_std",
            data=np.asarray(hourly_std, dtype=float),
            compression="gzip",
        )

    # stats.create_dataset(
    #     "hourly_window_count",
    #     data=hourly_window_count,
    # )

    psd.attrs["units"] = psd_units


def write_waveform_references(
    day,
    waveform_files,
    file_starttime,
    file_endtime,
    response_file=None,
):
    """
    Store references to the original waveform and response files.

    Times are Unix timestamps in UTC.
    """

    raw = day["raw_data"]

    waveform_files = [str(f) for f in waveform_files]
    file_starttime = np.asarray(file_starttime, dtype=float)
    file_endtime = np.asarray(file_endtime, dtype=float)

    if len(waveform_files) != len(file_starttime):
        raise ValueError("One start time is required per waveform file.")

    if len(waveform_files) != len(file_endtime):
        raise ValueError("One end time is required per waveform file.")

    string_dtype = h5py.string_dtype(encoding="utf-8")

    raw.create_dataset(
        "waveform_files",
        data=np.asarray(waveform_files, dtype=object),
        dtype=string_dtype,
    )

    raw.create_dataset("file_starttime", data=file_starttime)
    raw.create_dataset("file_endtime", data=file_endtime)

    if response_file is not None:
        raw.create_dataset(
            "response_file",
            data=str(response_file),
            dtype=string_dtype,
        )


def read_daily_psd(h5, station, channel, date):
    """
    Retrieve daily PSD data from an open HDF5 archive.
    """

    day = h5[f"{station}/{channel}/{date}"]

    psd = day["psd"]
    stats = day["statistics"]

    result = {
        "frequency": psd["frequency"][:],
        "hourly_median": psd["hourly_median"][:],
        "hourly_window_count": stats["hourly_window_count"][:],
        "metadata": dict(day.attrs),
    }

    for name in ("hourly_mean", "hourly_std"):
        if name in psd:
            result[name] = psd[name][:]

    return result
    
