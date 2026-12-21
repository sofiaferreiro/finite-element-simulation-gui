
# Scientific Computing GUI for Finite Element Simulations

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![PyQt6](https://img.shields.io/badge/PyQt6-41CD52?style=for-the-badge&logo=qt&logoColor=white)
![Gmsh](https://img.shields.io/badge/Gmsh-0053A1?style=for-the-badge)
![FreeFEM++](https://img.shields.io/badge/FreeFEM++-6A5ACD?style=for-the-badge)
![ParaView](https://img.shields.io/badge/ParaView-E67E22?style=for-the-badge)
![FEM](https://img.shields.io/badge/Finite_Element_Method-238636?style=for-the-badge)

## Project Overview

This project was developed during my research internship at the Galician Centre for Mathematical Research and Technology (CITMAga) in September 2025, as part of my Master's degree in Industrial Mathematics.

The main objective was to develop a Python-based graphical user interface (GUI) integrating different computational tools into a unified workflow for finite element simulations.

The application focuses on thermal modelling in additive manufacturing, combining mesh generation, numerical simulation and scientific visualisation within a single computational environment.

## Project Objectives

- Develop a graphical interface for scientific computing.
- Integrate independent numerical simulation tools.
- Automate mesh generation and refinement.
- Simplify the configuration of physical and numerical parameters.
- Facilitate finite element simulations.
- Improve accessibility to computational modelling workflows.
- Reduce manual intervention throughout the simulation process.

## Computational Workflow

```mermaid
flowchart TD
    A[Graphical User Interface - PyQt6]
    A --> B[Geometry and Material Configuration]
    B --> C[Mesh Generation - Gmsh]
    C --> D[Finite Element Simulation - FreeFEM++]
    D --> E[Simulation Results - VTK / VTU]
    E --> F[Scientific Visualisation - ParaView]
```

## Main Features

### Graphical User Interface

- Python-based desktop application.
- Interface development using PyQt6.
- Object-oriented programming.
- Configuration of simulation parameters.
- Integration of external computational tools.
- Multithreading using QThread.

### Mesh Generation and Pre-processing

- Three-dimensional mesh generation using Gmsh.
- Mesh refinement.
- Geometry configuration.
- Management of numerical discretisation parameters.
- Preparation of computational input files.

### Material Configuration

- Definition of thermal material properties.
- Management of structured JSON files.
- Configuration of physical parameters.
- Integration of material data into the simulation workflow.

### Numerical Simulation

- Integration of FreeFEM++.
- Finite element modelling.
- Thermal simulations applied to additive manufacturing.
- Automated execution of external numerical solvers.
- Management of simulation input and output files.

### Scientific Visualisation

- Integration with ParaView.
- Management of VTK and VTU files.
- Visualisation of computational meshes.
- Post-processing of numerical simulation results.
- Analysis of thermal fields.

## Technologies and Tools

| Technology | Application |
|---|---|
| Python | Scientific software development and automation |
| PyQt6 | Graphical user interface development |
| QThread | Multithreaded execution |
| Gmsh | Mesh generation and refinement |
| FreeFEM++ | Finite element simulations |
| ParaView | Scientific visualisation |
| JSON | Material properties and structured data |
| VTK / VTU | Numerical simulation output |

## Technical Skills Demonstrated

- Scientific software development.
- Object-oriented programming.
- Graphical user interface design.
- Multithreaded programming.
- Computational workflow automation.
- Numerical methods.
- Finite element modelling.
- Computational mesh generation.
- Software integration.
- Scientific data processing.
- Technical documentation.

## Research Context

**Institution:** Galician Centre for Mathematical Research and Technology (CITMAga).

**Period:** September 2025.

**Academic programme:** MSc in Industrial Mathematics.

**Specialisation:** Numerical Simulation.

**Research area:** Scientific computing, numerical simulation and additive manufacturing.


## Installation and Usage

### Prerequisites

- Python 3
- FreeFEM++
- ParaView

FreeFEM++ and ParaView must be installed separately.

### Python Dependencies

Install the required Python packages:

```bash
pip install -r requirements.txt
```

### Launch the Application

From the repository root, run:

```bash
python src/GUI8.py
```

### Current Limitations

- The application was originally developed within a research environment.
- Some simulation examples require additional FreeFEM++ macros.
- Compatibility with different operating systems has not yet been fully tested.
- The complete simulation workflow requires further validation after repository restructuring.


## Project Status

The graphical interface was developed as part of a research internship.

The repository is currently being organised and documented for portfolio purposes. Source code, examples and technical documentation will be incorporated subject to the applicable publication permissions.

## Author

**Sofía Ferreiro Bello**

Physics Graduate | MSc in Industrial Mathematics | PhD Student

[![LinkedIn](https://img.shields.io/badge/LinkedIn-0077B5?style=for-the-badge&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/sofía-ferreiro-bello-9a2826189)
[![GitHub](https://img.shields.io/badge/GitHub-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/sofiaferreiro)
[![Email](https://img.shields.io/badge/Email-D14836?style=for-the-badge&logo=gmail&logoColor=white)](mailto:sofiaferbello@gmail.com)
