{
  "format": 13,
  "name": "Two-storey 3D frame",
  "units": "kN-m",
  "temperature_unit": "C",
  "active_dofs": [
    true,
    true,
    true,
    true,
    true,
    true
  ],
  "project": {
    "project": "",
    "client": "",
    "part": "",
    "designed_by": "",
    "checked_by": ""
  },
  "materials": [
    {
      "name": "C30",
      "E": 32500000.0,
      "nu": 0.2,
      "weight": 25.0,
      "fy": null,
      "fu": null,
      "fc": null,
      "fyr": null,
      "fyw": null,
      "alpha": null,
      "grade": null,
      "concrete_class": null,
      "rebar_grade": null,
      "tie_grade": null
    }
  ],
  "sections": [
    {
      "name": "COL40x40",
      "material": "C30",
      "A": 0.16000000000000003,
      "I2": 0.002133333333333334,
      "I3": 0.002133333333333334,
      "J": 0.0036053333333333345,
      "As2": 0.13333333333333336,
      "As3": 0.13333333333333336,
      "shape": "rectangle",
      "dims": {
        "depth": 0.4,
        "width": 0.4
      },
      "Wel2": 0.01066666666666667,
      "Wel3": 0.01066666666666667,
      "Wpl2": 0.016000000000000004,
      "Wpl3": 0.016000000000000004,
      "Iw": 0.0,
      "rebar": null,
      "source": null,
      "shear_centre": [
        0.0,
        0.0
      ],
      "I23": 0.0
    },
    {
      "name": "BEAM30x60",
      "material": "C30",
      "A": 0.18,
      "I2": 0.0013499999999999996,
      "I3": 0.0053999999999999986,
      "J": 0.003707859374999999,
      "As2": 0.15,
      "As3": 0.15,
      "shape": "rectangle",
      "dims": {
        "depth": 0.6,
        "width": 0.3
      },
      "Wel2": 0.009,
      "Wel3": 0.018,
      "Wpl2": 0.0135,
      "Wpl3": 0.027,
      "Iw": 0.0,
      "rebar": null,
      "source": null,
      "shear_centre": [
        0.0,
        0.0
      ],
      "I23": 0.0
    }
  ],
  "nonprismatic": [],
  "joint_patterns": [],
  "nodes": [
    {
      "name": "N000",
      "x": 0.0,
      "y": 0.0,
      "z": 0.0,
      "restraint": [
        true,
        true,
        true,
        true,
        true,
        true
      ],
      "spring": [
        0.0,
        0.0,
        0.0,
        0.0,
        0.0,
        0.0
      ],
      "spring_coupled": null,
      "mass": 0.0
    },
    {
      "name": "N010",
      "x": 0.0,
      "y": 5.0,
      "z": 0.0,
      "restraint": [
        true,
        true,
        true,
        true,
        true,
        true
      ],
      "spring": [
        0.0,
        0.0,
        0.0,
        0.0,
        0.0,
        0.0
      ],
      "spring_coupled": null,
      "mass": 0.0
    },
    {
      "name": "N100",
      "x": 6.0,
      "y": 0.0,
      "z": 0.0,
      "restraint": [
        true,
        true,
        true,
        true,
        true,
        true
      ],
      "spring": [
        0.0,
        0.0,
        0.0,
        0.0,
        0.0,
        0.0
      ],
      "spring_coupled": null,
      "mass": 0.0
    },
    {
      "name": "N110",
      "x": 6.0,
      "y": 5.0,
      "z": 0.0,
      "restraint": [
        true,
        true,
        true,
        true,
        true,
        true
      ],
      "spring": [
        0.0,
        0.0,
        0.0,
        0.0,
        0.0,
        0.0
      ],
      "spring_coupled": null,
      "mass": 0.0
    },
    {
      "name": "N200",
      "x": 12.0,
      "y": 0.0,
      "z": 0.0,
      "restraint": [
        true,
        true,
        true,
        true,
        true,
        true
      ],
      "spring": [
        0.0,
        0.0,
        0.0,
        0.0,
        0.0,
        0.0
      ],
      "spring_coupled": null,
      "mass": 0.0
    },
    {
      "name": "N210",
      "x": 12.0,
      "y": 5.0,
      "z": 0.0,
      "restraint": [
        true,
        true,
        true,
        true,
        true,
        true
      ],
      "spring": [
        0.0,
        0.0,
        0.0,
        0.0,
        0.0,
        0.0
      ],
      "spring_coupled": null,
      "mass": 0.0
    },
    {
      "name": "N001",
      "x": 0.0,
      "y": 0.0,
      "z": 3.6,
      "restraint": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "spring": [
        0.0,
        0.0,
        0.0,
        0.0,
        0.0,
        0.0
      ],
      "spring_coupled": null,
      "mass": 0.0
    },
    {
      "name": "N011",
      "x": 0.0,
      "y": 5.0,
      "z": 3.6,
      "restraint": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "spring": [
        0.0,
        0.0,
        0.0,
        0.0,
        0.0,
        0.0
      ],
      "spring_coupled": null,
      "mass": 0.0
    },
    {
      "name": "N101",
      "x": 6.0,
      "y": 0.0,
      "z": 3.6,
      "restraint": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "spring": [
        0.0,
        0.0,
        0.0,
        0.0,
        0.0,
        0.0
      ],
      "spring_coupled": null,
      "mass": 0.0
    },
    {
      "name": "N111",
      "x": 6.0,
      "y": 5.0,
      "z": 3.6,
      "restraint": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "spring": [
        0.0,
        0.0,
        0.0,
        0.0,
        0.0,
        0.0
      ],
      "spring_coupled": null,
      "mass": 0.0
    },
    {
      "name": "N201",
      "x": 12.0,
      "y": 0.0,
      "z": 3.6,
      "restraint": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "spring": [
        0.0,
        0.0,
        0.0,
        0.0,
        0.0,
        0.0
      ],
      "spring_coupled": null,
      "mass": 0.0
    },
    {
      "name": "N211",
      "x": 12.0,
      "y": 5.0,
      "z": 3.6,
      "restraint": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "spring": [
        0.0,
        0.0,
        0.0,
        0.0,
        0.0,
        0.0
      ],
      "spring_coupled": null,
      "mass": 0.0
    },
    {
      "name": "N002",
      "x": 0.0,
      "y": 0.0,
      "z": 7.2,
      "restraint": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "spring": [
        0.0,
        0.0,
        0.0,
        0.0,
        0.0,
        0.0
      ],
      "spring_coupled": null,
      "mass": 0.0
    },
    {
      "name": "N012",
      "x": 0.0,
      "y": 5.0,
      "z": 7.2,
      "restraint": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "spring": [
        0.0,
        0.0,
        0.0,
        0.0,
        0.0,
        0.0
      ],
      "spring_coupled": null,
      "mass": 0.0
    },
    {
      "name": "N102",
      "x": 6.0,
      "y": 0.0,
      "z": 7.2,
      "restraint": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "spring": [
        0.0,
        0.0,
        0.0,
        0.0,
        0.0,
        0.0
      ],
      "spring_coupled": null,
      "mass": 0.0
    },
    {
      "name": "N112",
      "x": 6.0,
      "y": 5.0,
      "z": 7.2,
      "restraint": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "spring": [
        0.0,
        0.0,
        0.0,
        0.0,
        0.0,
        0.0
      ],
      "spring_coupled": null,
      "mass": 0.0
    },
    {
      "name": "N202",
      "x": 12.0,
      "y": 0.0,
      "z": 7.2,
      "restraint": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "spring": [
        0.0,
        0.0,
        0.0,
        0.0,
        0.0,
        0.0
      ],
      "spring_coupled": null,
      "mass": 0.0
    },
    {
      "name": "N212",
      "x": 12.0,
      "y": 5.0,
      "z": 7.2,
      "restraint": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "spring": [
        0.0,
        0.0,
        0.0,
        0.0,
        0.0,
        0.0
      ],
      "spring_coupled": null,
      "mass": 0.0
    }
  ],
  "frames": [
    {
      "name": "C001",
      "node_i": "N000",
      "node_j": "N001",
      "section": "COL40x40",
      "angle": 0.0,
      "release_i": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "release_j": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "limit_compression": null,
      "limit_tension": null,
      "wall_i": false,
      "wall_j": false,
      "offset_i": 0.0,
      "offset_j": 0.0,
      "rigid_zone": 0.0
    },
    {
      "name": "C011",
      "node_i": "N010",
      "node_j": "N011",
      "section": "COL40x40",
      "angle": 0.0,
      "release_i": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "release_j": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "limit_compression": null,
      "limit_tension": null,
      "wall_i": false,
      "wall_j": false,
      "offset_i": 0.0,
      "offset_j": 0.0,
      "rigid_zone": 0.0
    },
    {
      "name": "C101",
      "node_i": "N100",
      "node_j": "N101",
      "section": "COL40x40",
      "angle": 0.0,
      "release_i": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "release_j": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "limit_compression": null,
      "limit_tension": null,
      "wall_i": false,
      "wall_j": false,
      "offset_i": 0.0,
      "offset_j": 0.0,
      "rigid_zone": 0.0
    },
    {
      "name": "C111",
      "node_i": "N110",
      "node_j": "N111",
      "section": "COL40x40",
      "angle": 0.0,
      "release_i": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "release_j": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "limit_compression": null,
      "limit_tension": null,
      "wall_i": false,
      "wall_j": false,
      "offset_i": 0.0,
      "offset_j": 0.0,
      "rigid_zone": 0.0
    },
    {
      "name": "C201",
      "node_i": "N200",
      "node_j": "N201",
      "section": "COL40x40",
      "angle": 0.0,
      "release_i": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "release_j": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "limit_compression": null,
      "limit_tension": null,
      "wall_i": false,
      "wall_j": false,
      "offset_i": 0.0,
      "offset_j": 0.0,
      "rigid_zone": 0.0
    },
    {
      "name": "C211",
      "node_i": "N210",
      "node_j": "N211",
      "section": "COL40x40",
      "angle": 0.0,
      "release_i": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "release_j": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "limit_compression": null,
      "limit_tension": null,
      "wall_i": false,
      "wall_j": false,
      "offset_i": 0.0,
      "offset_j": 0.0,
      "rigid_zone": 0.0
    },
    {
      "name": "BX001",
      "node_i": "N001",
      "node_j": "N101",
      "section": "BEAM30x60",
      "angle": 0.0,
      "release_i": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "release_j": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "limit_compression": null,
      "limit_tension": null,
      "wall_i": false,
      "wall_j": false,
      "offset_i": 0.0,
      "offset_j": 0.0,
      "rigid_zone": 0.0
    },
    {
      "name": "BX101",
      "node_i": "N101",
      "node_j": "N201",
      "section": "BEAM30x60",
      "angle": 0.0,
      "release_i": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "release_j": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "limit_compression": null,
      "limit_tension": null,
      "wall_i": false,
      "wall_j": false,
      "offset_i": 0.0,
      "offset_j": 0.0,
      "rigid_zone": 0.0
    },
    {
      "name": "BX011",
      "node_i": "N011",
      "node_j": "N111",
      "section": "BEAM30x60",
      "angle": 0.0,
      "release_i": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "release_j": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "limit_compression": null,
      "limit_tension": null,
      "wall_i": false,
      "wall_j": false,
      "offset_i": 0.0,
      "offset_j": 0.0,
      "rigid_zone": 0.0
    },
    {
      "name": "BX111",
      "node_i": "N111",
      "node_j": "N211",
      "section": "BEAM30x60",
      "angle": 0.0,
      "release_i": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "release_j": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "limit_compression": null,
      "limit_tension": null,
      "wall_i": false,
      "wall_j": false,
      "offset_i": 0.0,
      "offset_j": 0.0,
      "rigid_zone": 0.0
    },
    {
      "name": "BY01",
      "node_i": "N001",
      "node_j": "N011",
      "section": "BEAM30x60",
      "angle": 0.0,
      "release_i": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "release_j": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "limit_compression": null,
      "limit_tension": null,
      "wall_i": false,
      "wall_j": false,
      "offset_i": 0.0,
      "offset_j": 0.0,
      "rigid_zone": 0.0
    },
    {
      "name": "BY11",
      "node_i": "N101",
      "node_j": "N111",
      "section": "BEAM30x60",
      "angle": 0.0,
      "release_i": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "release_j": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "limit_compression": null,
      "limit_tension": null,
      "wall_i": false,
      "wall_j": false,
      "offset_i": 0.0,
      "offset_j": 0.0,
      "rigid_zone": 0.0
    },
    {
      "name": "BY21",
      "node_i": "N201",
      "node_j": "N211",
      "section": "BEAM30x60",
      "angle": 0.0,
      "release_i": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "release_j": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "limit_compression": null,
      "limit_tension": null,
      "wall_i": false,
      "wall_j": false,
      "offset_i": 0.0,
      "offset_j": 0.0,
      "rigid_zone": 0.0
    },
    {
      "name": "C002",
      "node_i": "N001",
      "node_j": "N002",
      "section": "COL40x40",
      "angle": 0.0,
      "release_i": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "release_j": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "limit_compression": null,
      "limit_tension": null,
      "wall_i": false,
      "wall_j": false,
      "offset_i": 0.0,
      "offset_j": 0.0,
      "rigid_zone": 0.0
    },
    {
      "name": "C012",
      "node_i": "N011",
      "node_j": "N012",
      "section": "COL40x40",
      "angle": 0.0,
      "release_i": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "release_j": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "limit_compression": null,
      "limit_tension": null,
      "wall_i": false,
      "wall_j": false,
      "offset_i": 0.0,
      "offset_j": 0.0,
      "rigid_zone": 0.0
    },
    {
      "name": "C102",
      "node_i": "N101",
      "node_j": "N102",
      "section": "COL40x40",
      "angle": 0.0,
      "release_i": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "release_j": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "limit_compression": null,
      "limit_tension": null,
      "wall_i": false,
      "wall_j": false,
      "offset_i": 0.0,
      "offset_j": 0.0,
      "rigid_zone": 0.0
    },
    {
      "name": "C112",
      "node_i": "N111",
      "node_j": "N112",
      "section": "COL40x40",
      "angle": 0.0,
      "release_i": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "release_j": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "limit_compression": null,
      "limit_tension": null,
      "wall_i": false,
      "wall_j": false,
      "offset_i": 0.0,
      "offset_j": 0.0,
      "rigid_zone": 0.0
    },
    {
      "name": "C202",
      "node_i": "N201",
      "node_j": "N202",
      "section": "COL40x40",
      "angle": 0.0,
      "release_i": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "release_j": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "limit_compression": null,
      "limit_tension": null,
      "wall_i": false,
      "wall_j": false,
      "offset_i": 0.0,
      "offset_j": 0.0,
      "rigid_zone": 0.0
    },
    {
      "name": "C212",
      "node_i": "N211",
      "node_j": "N212",
      "section": "COL40x40",
      "angle": 0.0,
      "release_i": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "release_j": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "limit_compression": null,
      "limit_tension": null,
      "wall_i": false,
      "wall_j": false,
      "offset_i": 0.0,
      "offset_j": 0.0,
      "rigid_zone": 0.0
    },
    {
      "name": "BX002",
      "node_i": "N002",
      "node_j": "N102",
      "section": "BEAM30x60",
      "angle": 0.0,
      "release_i": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "release_j": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "limit_compression": null,
      "limit_tension": null,
      "wall_i": false,
      "wall_j": false,
      "offset_i": 0.0,
      "offset_j": 0.0,
      "rigid_zone": 0.0
    },
    {
      "name": "BX102",
      "node_i": "N102",
      "node_j": "N202",
      "section": "BEAM30x60",
      "angle": 0.0,
      "release_i": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "release_j": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "limit_compression": null,
      "limit_tension": null,
      "wall_i": false,
      "wall_j": false,
      "offset_i": 0.0,
      "offset_j": 0.0,
      "rigid_zone": 0.0
    },
    {
      "name": "BX012",
      "node_i": "N012",
      "node_j": "N112",
      "section": "BEAM30x60",
      "angle": 0.0,
      "release_i": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "release_j": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "limit_compression": null,
      "limit_tension": null,
      "wall_i": false,
      "wall_j": false,
      "offset_i": 0.0,
      "offset_j": 0.0,
      "rigid_zone": 0.0
    },
    {
      "name": "BX112",
      "node_i": "N112",
      "node_j": "N212",
      "section": "BEAM30x60",
      "angle": 0.0,
      "release_i": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "release_j": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "limit_compression": null,
      "limit_tension": null,
      "wall_i": false,
      "wall_j": false,
      "offset_i": 0.0,
      "offset_j": 0.0,
      "rigid_zone": 0.0
    },
    {
      "name": "BY02",
      "node_i": "N002",
      "node_j": "N012",
      "section": "BEAM30x60",
      "angle": 0.0,
      "release_i": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "release_j": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "limit_compression": null,
      "limit_tension": null,
      "wall_i": false,
      "wall_j": false,
      "offset_i": 0.0,
      "offset_j": 0.0,
      "rigid_zone": 0.0
    },
    {
      "name": "BY12",
      "node_i": "N102",
      "node_j": "N112",
      "section": "BEAM30x60",
      "angle": 0.0,
      "release_i": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "release_j": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "limit_compression": null,
      "limit_tension": null,
      "wall_i": false,
      "wall_j": false,
      "offset_i": 0.0,
      "offset_j": 0.0,
      "rigid_zone": 0.0
    },
    {
      "name": "BY22",
      "node_i": "N202",
      "node_j": "N212",
      "section": "BEAM30x60",
      "angle": 0.0,
      "release_i": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "release_j": [
        false,
        false,
        false,
        false,
        false,
        false
      ],
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "limit_compression": null,
      "limit_tension": null,
      "wall_i": false,
      "wall_j": false,
      "offset_i": 0.0,
      "offset_j": 0.0,
      "rigid_zone": 0.0
    }
  ],
  "shell_sections": [],
  "shells": [],
  "load_cases": [
    {
      "name": "DEAD",
      "self_weight": 1.0,
      "nodal": [],
      "distributed": [
        {
          "frame": "BX001",
          "direction": "Gravity",
          "value": 12.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX101",
          "direction": "Gravity",
          "value": 12.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX011",
          "direction": "Gravity",
          "value": 12.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX111",
          "direction": "Gravity",
          "value": 12.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY01",
          "direction": "Gravity",
          "value": 12.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY11",
          "direction": "Gravity",
          "value": 12.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY21",
          "direction": "Gravity",
          "value": 12.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX002",
          "direction": "Gravity",
          "value": 12.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX102",
          "direction": "Gravity",
          "value": 12.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX012",
          "direction": "Gravity",
          "value": 12.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX112",
          "direction": "Gravity",
          "value": 12.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY02",
          "direction": "Gravity",
          "value": 12.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY12",
          "direction": "Gravity",
          "value": 12.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY22",
          "direction": "Gravity",
          "value": 12.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        }
      ],
      "point": [],
      "shell": [],
      "ground": [],
      "analysis": "linear",
      "initial_case": null,
      "n_steps": 10,
      "max_iter": 50,
      "tol": 1e-10,
      "geometry": "none",
      "frame_temperature": [],
      "shell_temperature": [],
      "shell_pressure": [],
      "action": null,
      "action_en1990": null,
      "action_asce7": null
    },
    {
      "name": "LIVE",
      "self_weight": 0.0,
      "nodal": [],
      "distributed": [
        {
          "frame": "BX001",
          "direction": "Gravity",
          "value": 8.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX101",
          "direction": "Gravity",
          "value": 8.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX011",
          "direction": "Gravity",
          "value": 8.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX111",
          "direction": "Gravity",
          "value": 8.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY01",
          "direction": "Gravity",
          "value": 8.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY11",
          "direction": "Gravity",
          "value": 8.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY21",
          "direction": "Gravity",
          "value": 8.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX002",
          "direction": "Gravity",
          "value": 8.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX102",
          "direction": "Gravity",
          "value": 8.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX012",
          "direction": "Gravity",
          "value": 8.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX112",
          "direction": "Gravity",
          "value": 8.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY02",
          "direction": "Gravity",
          "value": 8.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY12",
          "direction": "Gravity",
          "value": 8.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY22",
          "direction": "Gravity",
          "value": 8.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        }
      ],
      "point": [],
      "shell": [],
      "ground": [],
      "analysis": "linear",
      "initial_case": null,
      "n_steps": 10,
      "max_iter": 50,
      "tol": 1e-10,
      "geometry": "none",
      "frame_temperature": [],
      "shell_temperature": [],
      "shell_pressure": [],
      "action": null,
      "action_en1990": null,
      "action_asce7": null
    },
    {
      "name": "WIND",
      "self_weight": 0.0,
      "nodal": [
        {
          "node": "N001",
          "values": [
            15.0,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N002",
          "values": [
            10.0,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N011",
          "values": [
            15.0,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N012",
          "values": [
            10.0,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        }
      ],
      "distributed": [],
      "point": [],
      "shell": [],
      "ground": [],
      "analysis": "linear",
      "initial_case": null,
      "n_steps": 10,
      "max_iter": 50,
      "tol": 1e-10,
      "geometry": "none",
      "frame_temperature": [],
      "shell_temperature": [],
      "shell_pressure": [],
      "action": null,
      "action_en1990": null,
      "action_asce7": null
    }
  ],
  "combinations": [
    {
      "name": "ULS1",
      "factors": {
        "DEAD": 1.35,
        "LIVE": 1.5
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "ULS2",
      "factors": {
        "DEAD": 1.35,
        "LIVE": 1.05,
        "WIND": 1.5
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "ENV",
      "factors": {
        "ULS1": 1.0,
        "ULS2": 1.0
      },
      "kind": "envelope",
      "basis": null
    }
  ],
  "line_springs": [],
  "area_springs": [],
  "frame_design": {},
  "link_properties": [],
  "links": [],
  "groups": [],
  "diaphragms": [],
  "spectra": [],
  "spectrum_cases": []
}