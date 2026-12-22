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

## Running a service

To run a selected service run the following command from projects main 
directory.

```bash
docker run --env-file ./services/<service-directory>/.env -v ./data:/data --name <container-name> <image-name>
```
