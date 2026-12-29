# Crop Yield Prediction

## Prerequisites

Before running the project, make sure the following tools are installed:

* Docker

## Building a service

To build a selected service run the following command from projects main 
directory.

```bash
docker build -t <image-name> ./services/<service-directory>
```

## Configuration

Copy `services/<service-directory>/.env.template` to `.env` in the same
directory and fill in the paths. For the `data` service they are relative to
`DATA_DIR`:

* `RAW_SUBDIR` - directory with the fields of one country, e.g. `Raw/Germany`
* `PREPROCESSED_SUBDIR` - path to the NetCDF **file** of one country, e.g.
  `Preprocessed/Germany/merge_s2-soil-dem-weather-coords.nc`

## Running a service

To run a selected service run the following command from projects main 
directory.

```bash
docker run --env-file ./services/<service-directory>/.env -v ./data:/data --name <container-name> <image-name>
```
