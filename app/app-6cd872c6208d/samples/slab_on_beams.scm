{
  "format": 13,
  "name": "Slab on beams",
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
      "name": "COL40",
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
      "name": "S0_0_0",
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
      "name": "S0_1_0",
      "x": 0.75,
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
      "name": "S0_2_0",
      "x": 1.5,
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
      "name": "S0_3_0",
      "x": 2.25,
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
      "name": "S0_4_0",
      "x": 3.0,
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
      "name": "S0_5_0",
      "x": 3.75,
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
      "name": "S0_6_0",
      "x": 4.5,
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
      "name": "S0_7_0",
      "x": 5.25,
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
      "name": "S0_8_0",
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
      "name": "S0_0_1",
      "x": 0.0,
      "y": 0.625,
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
      "name": "S0_1_1",
      "x": 0.75,
      "y": 0.625,
      "z": 3.5999999999999996,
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
      "name": "S0_2_1",
      "x": 1.5,
      "y": 0.625,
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
      "name": "S0_3_1",
      "x": 2.25,
      "y": 0.625,
      "z": 3.6000000000000005,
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
      "name": "S0_4_1",
      "x": 3.0,
      "y": 0.625,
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
      "name": "S0_5_1",
      "x": 3.75,
      "y": 0.625,
      "z": 3.6000000000000005,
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
      "name": "S0_6_1",
      "x": 4.5,
      "y": 0.625,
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
      "name": "S0_7_1",
      "x": 5.25,
      "y": 0.625,
      "z": 3.5999999999999996,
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
      "name": "S0_8_1",
      "x": 6.0,
      "y": 0.625,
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
      "name": "S0_0_2",
      "x": 0.0,
      "y": 1.25,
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
      "name": "S0_1_2",
      "x": 0.75,
      "y": 1.25,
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
      "name": "S0_2_2",
      "x": 1.5,
      "y": 1.25,
      "z": 3.6000000000000005,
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
      "name": "S0_3_2",
      "x": 2.25,
      "y": 1.25,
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
      "name": "S0_4_2",
      "x": 3.0,
      "y": 1.25,
      "z": 3.6000000000000005,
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
      "name": "S0_5_2",
      "x": 3.75,
      "y": 1.25,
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
      "name": "S0_6_2",
      "x": 4.5,
      "y": 1.25,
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
      "name": "S0_7_2",
      "x": 5.25,
      "y": 1.25,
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
      "name": "S0_8_2",
      "x": 6.0,
      "y": 1.25,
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
      "name": "S0_0_3",
      "x": 0.0,
      "y": 1.875,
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
      "name": "S0_1_3",
      "x": 0.75,
      "y": 1.875,
      "z": 3.6000000000000005,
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
      "name": "S0_2_3",
      "x": 1.5,
      "y": 1.875,
      "z": 3.5999999999999996,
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
      "name": "S0_3_3",
      "x": 2.25,
      "y": 1.875,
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
      "name": "S0_4_3",
      "x": 3.0,
      "y": 1.875,
      "z": 3.5999999999999996,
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
      "name": "S0_5_3",
      "x": 3.75,
      "y": 1.875,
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
      "name": "S0_6_3",
      "x": 4.5,
      "y": 1.875,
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
      "name": "S0_7_3",
      "x": 5.25,
      "y": 1.875,
      "z": 3.6000000000000005,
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
      "name": "S0_8_3",
      "x": 6.0,
      "y": 1.875,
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
      "name": "S0_0_4",
      "x": 0.0,
      "y": 2.5,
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
      "name": "S0_1_4",
      "x": 0.75,
      "y": 2.5,
      "z": 3.5999999999999996,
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
      "name": "S0_2_4",
      "x": 1.5,
      "y": 2.5,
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
      "name": "S0_3_4",
      "x": 2.25,
      "y": 2.5,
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
      "name": "S0_4_4",
      "x": 3.0,
      "y": 2.5,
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
      "name": "S0_5_4",
      "x": 3.75,
      "y": 2.5,
      "z": 3.5999999999999996,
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
      "name": "S0_6_4",
      "x": 4.5,
      "y": 2.5,
      "z": 3.6000000000000005,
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
      "name": "S0_7_4",
      "x": 5.25,
      "y": 2.5,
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
      "name": "S0_8_4",
      "x": 6.0,
      "y": 2.5,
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
      "name": "S0_0_5",
      "x": 0.0,
      "y": 3.125,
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
      "name": "S0_1_5",
      "x": 0.75,
      "y": 3.125,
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
      "name": "S0_2_5",
      "x": 1.5,
      "y": 3.125,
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
      "name": "S0_3_5",
      "x": 2.25,
      "y": 3.125,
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
      "name": "S0_4_5",
      "x": 3.0,
      "y": 3.125,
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
      "name": "S0_5_5",
      "x": 3.75,
      "y": 3.125,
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
      "name": "S0_6_5",
      "x": 4.5,
      "y": 3.125,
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
      "name": "S0_7_5",
      "x": 5.25,
      "y": 3.125,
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
      "name": "S0_8_5",
      "x": 6.0,
      "y": 3.125,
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
      "name": "S0_0_6",
      "x": 0.0,
      "y": 3.75,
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
      "name": "S0_1_6",
      "x": 0.75,
      "y": 3.75,
      "z": 3.6000000000000005,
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
      "name": "S0_2_6",
      "x": 1.5,
      "y": 3.75,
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
      "name": "S0_3_6",
      "x": 2.25,
      "y": 3.75,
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
      "name": "S0_4_6",
      "x": 3.0,
      "y": 3.75,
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
      "name": "S0_5_6",
      "x": 3.75,
      "y": 3.75,
      "z": 3.5999999999999996,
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
      "name": "S0_6_6",
      "x": 4.5,
      "y": 3.75,
      "z": 3.5999999999999996,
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
      "name": "S0_7_6",
      "x": 5.25,
      "y": 3.75,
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
      "name": "S0_8_6",
      "x": 6.0,
      "y": 3.75,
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
      "name": "S0_0_7",
      "x": 0.0,
      "y": 4.375,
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
      "name": "S0_1_7",
      "x": 0.75,
      "y": 4.375,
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
      "name": "S0_2_7",
      "x": 1.5,
      "y": 4.375,
      "z": 3.6000000000000005,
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
      "name": "S0_3_7",
      "x": 2.25,
      "y": 4.375,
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
      "name": "S0_4_7",
      "x": 3.0,
      "y": 4.375,
      "z": 3.5999999999999996,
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
      "name": "S0_5_7",
      "x": 3.75,
      "y": 4.375,
      "z": 3.6000000000000005,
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
      "name": "S0_6_7",
      "x": 4.5,
      "y": 4.375,
      "z": 3.6000000000000005,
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
      "name": "S0_7_7",
      "x": 5.25,
      "y": 4.375,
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
      "name": "S0_8_7",
      "x": 6.0,
      "y": 4.375,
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
      "name": "S0_0_8",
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
      "name": "S0_1_8",
      "x": 0.75,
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
      "name": "S0_2_8",
      "x": 1.5,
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
      "name": "S0_3_8",
      "x": 2.25,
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
      "name": "S0_4_8",
      "x": 3.0,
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
      "name": "S0_5_8",
      "x": 3.75,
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
      "name": "S0_6_8",
      "x": 4.5,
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
      "name": "S0_7_8",
      "x": 5.25,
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
      "name": "S0_8_8",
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
      "name": "S1_1_0",
      "x": 6.75,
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
      "name": "S1_2_0",
      "x": 7.5,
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
      "name": "S1_3_0",
      "x": 8.25,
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
      "name": "S1_4_0",
      "x": 9.0,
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
      "name": "S1_5_0",
      "x": 9.75,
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
      "name": "S1_6_0",
      "x": 10.5,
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
      "name": "S1_7_0",
      "x": 11.25,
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
      "name": "S1_8_0",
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
      "name": "S1_1_1",
      "x": 6.75,
      "y": 0.625,
      "z": 3.5999999999999996,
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
      "name": "S1_2_1",
      "x": 7.5,
      "y": 0.625,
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
      "name": "S1_3_1",
      "x": 8.25,
      "y": 0.625,
      "z": 3.6000000000000005,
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
      "name": "S1_4_1",
      "x": 9.0,
      "y": 0.625,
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
      "name": "S1_5_1",
      "x": 9.75,
      "y": 0.625,
      "z": 3.6000000000000005,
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
      "name": "S1_6_1",
      "x": 10.5,
      "y": 0.625,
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
      "name": "S1_7_1",
      "x": 11.25,
      "y": 0.625,
      "z": 3.5999999999999996,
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
      "name": "S1_8_1",
      "x": 12.0,
      "y": 0.625,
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
      "name": "S1_1_2",
      "x": 6.75,
      "y": 1.25,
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
      "name": "S1_2_2",
      "x": 7.5,
      "y": 1.25,
      "z": 3.6000000000000005,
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
      "name": "S1_3_2",
      "x": 8.25,
      "y": 1.25,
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
      "name": "S1_4_2",
      "x": 9.0,
      "y": 1.25,
      "z": 3.6000000000000005,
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
      "name": "S1_5_2",
      "x": 9.75,
      "y": 1.25,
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
      "name": "S1_6_2",
      "x": 10.5,
      "y": 1.25,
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
      "name": "S1_7_2",
      "x": 11.25,
      "y": 1.25,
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
      "name": "S1_8_2",
      "x": 12.0,
      "y": 1.25,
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
      "name": "S1_1_3",
      "x": 6.75,
      "y": 1.875,
      "z": 3.6000000000000005,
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
      "name": "S1_2_3",
      "x": 7.5,
      "y": 1.875,
      "z": 3.5999999999999996,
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
      "name": "S1_3_3",
      "x": 8.25,
      "y": 1.875,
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
      "name": "S1_4_3",
      "x": 9.0,
      "y": 1.875,
      "z": 3.5999999999999996,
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
      "name": "S1_5_3",
      "x": 9.75,
      "y": 1.875,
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
      "name": "S1_6_3",
      "x": 10.5,
      "y": 1.875,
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
      "name": "S1_7_3",
      "x": 11.25,
      "y": 1.875,
      "z": 3.6000000000000005,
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
      "name": "S1_8_3",
      "x": 12.0,
      "y": 1.875,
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
      "name": "S1_1_4",
      "x": 6.75,
      "y": 2.5,
      "z": 3.5999999999999996,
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
      "name": "S1_2_4",
      "x": 7.5,
      "y": 2.5,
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
      "name": "S1_3_4",
      "x": 8.25,
      "y": 2.5,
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
      "name": "S1_4_4",
      "x": 9.0,
      "y": 2.5,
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
      "name": "S1_5_4",
      "x": 9.75,
      "y": 2.5,
      "z": 3.5999999999999996,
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
      "name": "S1_6_4",
      "x": 10.5,
      "y": 2.5,
      "z": 3.6000000000000005,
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
      "name": "S1_7_4",
      "x": 11.25,
      "y": 2.5,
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
      "name": "S1_8_4",
      "x": 12.0,
      "y": 2.5,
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
      "name": "S1_1_5",
      "x": 6.75,
      "y": 3.125,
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
      "name": "S1_2_5",
      "x": 7.5,
      "y": 3.125,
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
      "name": "S1_3_5",
      "x": 8.25,
      "y": 3.125,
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
      "name": "S1_4_5",
      "x": 9.0,
      "y": 3.125,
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
      "name": "S1_5_5",
      "x": 9.75,
      "y": 3.125,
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
      "name": "S1_6_5",
      "x": 10.5,
      "y": 3.125,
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
      "name": "S1_7_5",
      "x": 11.25,
      "y": 3.125,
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
      "name": "S1_8_5",
      "x": 12.0,
      "y": 3.125,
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
      "name": "S1_1_6",
      "x": 6.75,
      "y": 3.75,
      "z": 3.6000000000000005,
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
      "name": "S1_2_6",
      "x": 7.5,
      "y": 3.75,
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
      "name": "S1_3_6",
      "x": 8.25,
      "y": 3.75,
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
      "name": "S1_4_6",
      "x": 9.0,
      "y": 3.75,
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
      "name": "S1_5_6",
      "x": 9.75,
      "y": 3.75,
      "z": 3.5999999999999996,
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
      "name": "S1_6_6",
      "x": 10.5,
      "y": 3.75,
      "z": 3.5999999999999996,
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
      "name": "S1_7_6",
      "x": 11.25,
      "y": 3.75,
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
      "name": "S1_8_6",
      "x": 12.0,
      "y": 3.75,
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
      "name": "S1_1_7",
      "x": 6.75,
      "y": 4.375,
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
      "name": "S1_2_7",
      "x": 7.5,
      "y": 4.375,
      "z": 3.6000000000000005,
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
      "name": "S1_3_7",
      "x": 8.25,
      "y": 4.375,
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
      "name": "S1_4_7",
      "x": 9.0,
      "y": 4.375,
      "z": 3.5999999999999996,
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
      "name": "S1_5_7",
      "x": 9.75,
      "y": 4.375,
      "z": 3.6000000000000005,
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
      "name": "S1_6_7",
      "x": 10.5,
      "y": 4.375,
      "z": 3.6000000000000005,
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
      "name": "S1_7_7",
      "x": 11.25,
      "y": 4.375,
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
      "name": "S1_8_7",
      "x": 12.0,
      "y": 4.375,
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
      "name": "S1_1_8",
      "x": 6.75,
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
      "name": "S1_2_8",
      "x": 7.5,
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
      "name": "S1_3_8",
      "x": 8.25,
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
      "name": "S1_4_8",
      "x": 9.0,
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
      "name": "S1_5_8",
      "x": 9.75,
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
      "name": "S1_6_8",
      "x": 10.5,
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
      "name": "S1_7_8",
      "x": 11.25,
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
      "name": "S1_8_8",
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
      "name": "M00",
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
      "name": "M01",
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
      "name": "M10",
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
      "name": "M11",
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
      "name": "M20",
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
      "name": "M21",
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
    }
  ],
  "frames": [
    {
      "name": "C00",
      "node_i": "M00",
      "node_j": "S0_0_0",
      "section": "COL40",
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
      "name": "C01",
      "node_i": "M01",
      "node_j": "S0_0_8",
      "section": "COL40",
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
      "name": "C10",
      "node_i": "M10",
      "node_j": "S0_8_0",
      "section": "COL40",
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
      "name": "C11",
      "node_i": "M11",
      "node_j": "S0_8_8",
      "section": "COL40",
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
      "name": "C20",
      "node_i": "M20",
      "node_j": "S1_8_0",
      "section": "COL40",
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
      "name": "C21",
      "node_i": "M21",
      "node_j": "S1_8_8",
      "section": "COL40",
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
      "name": "BX0",
      "node_i": "S0_0_0",
      "node_j": "S0_1_0",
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
      "name": "BX1",
      "node_i": "S0_1_0",
      "node_j": "S0_2_0",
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
      "name": "BX2",
      "node_i": "S0_2_0",
      "node_j": "S0_3_0",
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
      "name": "BX3",
      "node_i": "S0_3_0",
      "node_j": "S0_4_0",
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
      "name": "BX4",
      "node_i": "S0_4_0",
      "node_j": "S0_5_0",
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
      "name": "BX5",
      "node_i": "S0_5_0",
      "node_j": "S0_6_0",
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
      "name": "BX6",
      "node_i": "S0_6_0",
      "node_j": "S0_7_0",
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
      "name": "BX7",
      "node_i": "S0_7_0",
      "node_j": "S0_8_0",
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
      "name": "BX8",
      "node_i": "S0_8_0",
      "node_j": "S1_1_0",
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
      "name": "BX9",
      "node_i": "S1_1_0",
      "node_j": "S1_2_0",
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
      "name": "BX10",
      "node_i": "S1_2_0",
      "node_j": "S1_3_0",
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
      "name": "BX11",
      "node_i": "S1_3_0",
      "node_j": "S1_4_0",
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
      "name": "BX12",
      "node_i": "S1_4_0",
      "node_j": "S1_5_0",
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
      "name": "BX13",
      "node_i": "S1_5_0",
      "node_j": "S1_6_0",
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
      "name": "BX14",
      "node_i": "S1_6_0",
      "node_j": "S1_7_0",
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
      "name": "BX15",
      "node_i": "S1_7_0",
      "node_j": "S1_8_0",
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
      "name": "BX16",
      "node_i": "S0_0_8",
      "node_j": "S0_1_8",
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
      "name": "BX17",
      "node_i": "S0_1_8",
      "node_j": "S0_2_8",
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
      "name": "BX18",
      "node_i": "S0_2_8",
      "node_j": "S0_3_8",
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
      "name": "BX19",
      "node_i": "S0_3_8",
      "node_j": "S0_4_8",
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
      "name": "BX20",
      "node_i": "S0_4_8",
      "node_j": "S0_5_8",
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
      "name": "BX21",
      "node_i": "S0_5_8",
      "node_j": "S0_6_8",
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
      "name": "BX22",
      "node_i": "S0_6_8",
      "node_j": "S0_7_8",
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
      "name": "BX23",
      "node_i": "S0_7_8",
      "node_j": "S0_8_8",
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
      "name": "BX24",
      "node_i": "S0_8_8",
      "node_j": "S1_1_8",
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
      "name": "BX25",
      "node_i": "S1_1_8",
      "node_j": "S1_2_8",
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
      "name": "BX26",
      "node_i": "S1_2_8",
      "node_j": "S1_3_8",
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
      "name": "BX27",
      "node_i": "S1_3_8",
      "node_j": "S1_4_8",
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
      "name": "BX28",
      "node_i": "S1_4_8",
      "node_j": "S1_5_8",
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
      "name": "BX29",
      "node_i": "S1_5_8",
      "node_j": "S1_6_8",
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
      "name": "BX30",
      "node_i": "S1_6_8",
      "node_j": "S1_7_8",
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
      "name": "BX31",
      "node_i": "S1_7_8",
      "node_j": "S1_8_8",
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
      "name": "BY32",
      "node_i": "S0_0_0",
      "node_j": "S0_0_1",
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
      "name": "BY33",
      "node_i": "S0_0_1",
      "node_j": "S0_0_2",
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
      "name": "BY34",
      "node_i": "S0_0_2",
      "node_j": "S0_0_3",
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
      "name": "BY35",
      "node_i": "S0_0_3",
      "node_j": "S0_0_4",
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
      "name": "BY36",
      "node_i": "S0_0_4",
      "node_j": "S0_0_5",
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
      "name": "BY37",
      "node_i": "S0_0_5",
      "node_j": "S0_0_6",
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
      "name": "BY38",
      "node_i": "S0_0_6",
      "node_j": "S0_0_7",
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
      "name": "BY39",
      "node_i": "S0_0_7",
      "node_j": "S0_0_8",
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
      "name": "BY40",
      "node_i": "S0_8_0",
      "node_j": "S0_8_1",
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
      "name": "BY41",
      "node_i": "S0_8_1",
      "node_j": "S0_8_2",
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
      "name": "BY42",
      "node_i": "S0_8_2",
      "node_j": "S0_8_3",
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
      "name": "BY43",
      "node_i": "S0_8_3",
      "node_j": "S0_8_4",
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
      "name": "BY44",
      "node_i": "S0_8_4",
      "node_j": "S0_8_5",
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
      "name": "BY45",
      "node_i": "S0_8_5",
      "node_j": "S0_8_6",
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
      "name": "BY46",
      "node_i": "S0_8_6",
      "node_j": "S0_8_7",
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
      "name": "BY47",
      "node_i": "S0_8_7",
      "node_j": "S0_8_8",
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
      "name": "BY48",
      "node_i": "S1_8_0",
      "node_j": "S1_8_1",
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
      "name": "BY49",
      "node_i": "S1_8_1",
      "node_j": "S1_8_2",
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
      "name": "BY50",
      "node_i": "S1_8_2",
      "node_j": "S1_8_3",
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
      "name": "BY51",
      "node_i": "S1_8_3",
      "node_j": "S1_8_4",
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
      "name": "BY52",
      "node_i": "S1_8_4",
      "node_j": "S1_8_5",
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
      "name": "BY53",
      "node_i": "S1_8_5",
      "node_j": "S1_8_6",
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
      "name": "BY54",
      "node_i": "S1_8_6",
      "node_j": "S1_8_7",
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
      "name": "BY55",
      "node_i": "S1_8_7",
      "node_j": "S1_8_8",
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
  "shell_sections": [
    {
      "name": "SLAB15",
      "material": "C30",
      "thickness": 0.15,
      "shell_type": "thin"
    }
  ],
  "shells": [
    {
      "name": "S0_0_0",
      "nodes": [
        "S0_0_0",
        "S0_1_0",
        "S0_1_1",
        "S0_0_1"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_1_0",
      "nodes": [
        "S0_1_0",
        "S0_2_0",
        "S0_2_1",
        "S0_1_1"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_2_0",
      "nodes": [
        "S0_2_0",
        "S0_3_0",
        "S0_3_1",
        "S0_2_1"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_3_0",
      "nodes": [
        "S0_3_0",
        "S0_4_0",
        "S0_4_1",
        "S0_3_1"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_4_0",
      "nodes": [
        "S0_4_0",
        "S0_5_0",
        "S0_5_1",
        "S0_4_1"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_5_0",
      "nodes": [
        "S0_5_0",
        "S0_6_0",
        "S0_6_1",
        "S0_5_1"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_6_0",
      "nodes": [
        "S0_6_0",
        "S0_7_0",
        "S0_7_1",
        "S0_6_1"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_7_0",
      "nodes": [
        "S0_7_0",
        "S0_8_0",
        "S0_8_1",
        "S0_7_1"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_0_1",
      "nodes": [
        "S0_0_1",
        "S0_1_1",
        "S0_1_2",
        "S0_0_2"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_1_1",
      "nodes": [
        "S0_1_1",
        "S0_2_1",
        "S0_2_2",
        "S0_1_2"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_2_1",
      "nodes": [
        "S0_2_1",
        "S0_3_1",
        "S0_3_2",
        "S0_2_2"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_3_1",
      "nodes": [
        "S0_3_1",
        "S0_4_1",
        "S0_4_2",
        "S0_3_2"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_4_1",
      "nodes": [
        "S0_4_1",
        "S0_5_1",
        "S0_5_2",
        "S0_4_2"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_5_1",
      "nodes": [
        "S0_5_1",
        "S0_6_1",
        "S0_6_2",
        "S0_5_2"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_6_1",
      "nodes": [
        "S0_6_1",
        "S0_7_1",
        "S0_7_2",
        "S0_6_2"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_7_1",
      "nodes": [
        "S0_7_1",
        "S0_8_1",
        "S0_8_2",
        "S0_7_2"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_0_2",
      "nodes": [
        "S0_0_2",
        "S0_1_2",
        "S0_1_3",
        "S0_0_3"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_1_2",
      "nodes": [
        "S0_1_2",
        "S0_2_2",
        "S0_2_3",
        "S0_1_3"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_2_2",
      "nodes": [
        "S0_2_2",
        "S0_3_2",
        "S0_3_3",
        "S0_2_3"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_3_2",
      "nodes": [
        "S0_3_2",
        "S0_4_2",
        "S0_4_3",
        "S0_3_3"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_4_2",
      "nodes": [
        "S0_4_2",
        "S0_5_2",
        "S0_5_3",
        "S0_4_3"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_5_2",
      "nodes": [
        "S0_5_2",
        "S0_6_2",
        "S0_6_3",
        "S0_5_3"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_6_2",
      "nodes": [
        "S0_6_2",
        "S0_7_2",
        "S0_7_3",
        "S0_6_3"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_7_2",
      "nodes": [
        "S0_7_2",
        "S0_8_2",
        "S0_8_3",
        "S0_7_3"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_0_3",
      "nodes": [
        "S0_0_3",
        "S0_1_3",
        "S0_1_4",
        "S0_0_4"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_1_3",
      "nodes": [
        "S0_1_3",
        "S0_2_3",
        "S0_2_4",
        "S0_1_4"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_2_3",
      "nodes": [
        "S0_2_3",
        "S0_3_3",
        "S0_3_4",
        "S0_2_4"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_3_3",
      "nodes": [
        "S0_3_3",
        "S0_4_3",
        "S0_4_4",
        "S0_3_4"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_4_3",
      "nodes": [
        "S0_4_3",
        "S0_5_3",
        "S0_5_4",
        "S0_4_4"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_5_3",
      "nodes": [
        "S0_5_3",
        "S0_6_3",
        "S0_6_4",
        "S0_5_4"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_6_3",
      "nodes": [
        "S0_6_3",
        "S0_7_3",
        "S0_7_4",
        "S0_6_4"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_7_3",
      "nodes": [
        "S0_7_3",
        "S0_8_3",
        "S0_8_4",
        "S0_7_4"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_0_4",
      "nodes": [
        "S0_0_4",
        "S0_1_4",
        "S0_1_5",
        "S0_0_5"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_1_4",
      "nodes": [
        "S0_1_4",
        "S0_2_4",
        "S0_2_5",
        "S0_1_5"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_2_4",
      "nodes": [
        "S0_2_4",
        "S0_3_4",
        "S0_3_5",
        "S0_2_5"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_3_4",
      "nodes": [
        "S0_3_4",
        "S0_4_4",
        "S0_4_5",
        "S0_3_5"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_4_4",
      "nodes": [
        "S0_4_4",
        "S0_5_4",
        "S0_5_5",
        "S0_4_5"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_5_4",
      "nodes": [
        "S0_5_4",
        "S0_6_4",
        "S0_6_5",
        "S0_5_5"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_6_4",
      "nodes": [
        "S0_6_4",
        "S0_7_4",
        "S0_7_5",
        "S0_6_5"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_7_4",
      "nodes": [
        "S0_7_4",
        "S0_8_4",
        "S0_8_5",
        "S0_7_5"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_0_5",
      "nodes": [
        "S0_0_5",
        "S0_1_5",
        "S0_1_6",
        "S0_0_6"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_1_5",
      "nodes": [
        "S0_1_5",
        "S0_2_5",
        "S0_2_6",
        "S0_1_6"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_2_5",
      "nodes": [
        "S0_2_5",
        "S0_3_5",
        "S0_3_6",
        "S0_2_6"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_3_5",
      "nodes": [
        "S0_3_5",
        "S0_4_5",
        "S0_4_6",
        "S0_3_6"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_4_5",
      "nodes": [
        "S0_4_5",
        "S0_5_5",
        "S0_5_6",
        "S0_4_6"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_5_5",
      "nodes": [
        "S0_5_5",
        "S0_6_5",
        "S0_6_6",
        "S0_5_6"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_6_5",
      "nodes": [
        "S0_6_5",
        "S0_7_5",
        "S0_7_6",
        "S0_6_6"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_7_5",
      "nodes": [
        "S0_7_5",
        "S0_8_5",
        "S0_8_6",
        "S0_7_6"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_0_6",
      "nodes": [
        "S0_0_6",
        "S0_1_6",
        "S0_1_7",
        "S0_0_7"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_1_6",
      "nodes": [
        "S0_1_6",
        "S0_2_6",
        "S0_2_7",
        "S0_1_7"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_2_6",
      "nodes": [
        "S0_2_6",
        "S0_3_6",
        "S0_3_7",
        "S0_2_7"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_3_6",
      "nodes": [
        "S0_3_6",
        "S0_4_6",
        "S0_4_7",
        "S0_3_7"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_4_6",
      "nodes": [
        "S0_4_6",
        "S0_5_6",
        "S0_5_7",
        "S0_4_7"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_5_6",
      "nodes": [
        "S0_5_6",
        "S0_6_6",
        "S0_6_7",
        "S0_5_7"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_6_6",
      "nodes": [
        "S0_6_6",
        "S0_7_6",
        "S0_7_7",
        "S0_6_7"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_7_6",
      "nodes": [
        "S0_7_6",
        "S0_8_6",
        "S0_8_7",
        "S0_7_7"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_0_7",
      "nodes": [
        "S0_0_7",
        "S0_1_7",
        "S0_1_8",
        "S0_0_8"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_1_7",
      "nodes": [
        "S0_1_7",
        "S0_2_7",
        "S0_2_8",
        "S0_1_8"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_2_7",
      "nodes": [
        "S0_2_7",
        "S0_3_7",
        "S0_3_8",
        "S0_2_8"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_3_7",
      "nodes": [
        "S0_3_7",
        "S0_4_7",
        "S0_4_8",
        "S0_3_8"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_4_7",
      "nodes": [
        "S0_4_7",
        "S0_5_7",
        "S0_5_8",
        "S0_4_8"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_5_7",
      "nodes": [
        "S0_5_7",
        "S0_6_7",
        "S0_6_8",
        "S0_5_8"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_6_7",
      "nodes": [
        "S0_6_7",
        "S0_7_7",
        "S0_7_8",
        "S0_6_8"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S0_7_7",
      "nodes": [
        "S0_7_7",
        "S0_8_7",
        "S0_8_8",
        "S0_7_8"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_0_0",
      "nodes": [
        "S0_8_0",
        "S1_1_0",
        "S1_1_1",
        "S0_8_1"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_1_0",
      "nodes": [
        "S1_1_0",
        "S1_2_0",
        "S1_2_1",
        "S1_1_1"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_2_0",
      "nodes": [
        "S1_2_0",
        "S1_3_0",
        "S1_3_1",
        "S1_2_1"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_3_0",
      "nodes": [
        "S1_3_0",
        "S1_4_0",
        "S1_4_1",
        "S1_3_1"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_4_0",
      "nodes": [
        "S1_4_0",
        "S1_5_0",
        "S1_5_1",
        "S1_4_1"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_5_0",
      "nodes": [
        "S1_5_0",
        "S1_6_0",
        "S1_6_1",
        "S1_5_1"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_6_0",
      "nodes": [
        "S1_6_0",
        "S1_7_0",
        "S1_7_1",
        "S1_6_1"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_7_0",
      "nodes": [
        "S1_7_0",
        "S1_8_0",
        "S1_8_1",
        "S1_7_1"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_0_1",
      "nodes": [
        "S0_8_1",
        "S1_1_1",
        "S1_1_2",
        "S0_8_2"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_1_1",
      "nodes": [
        "S1_1_1",
        "S1_2_1",
        "S1_2_2",
        "S1_1_2"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_2_1",
      "nodes": [
        "S1_2_1",
        "S1_3_1",
        "S1_3_2",
        "S1_2_2"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_3_1",
      "nodes": [
        "S1_3_1",
        "S1_4_1",
        "S1_4_2",
        "S1_3_2"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_4_1",
      "nodes": [
        "S1_4_1",
        "S1_5_1",
        "S1_5_2",
        "S1_4_2"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_5_1",
      "nodes": [
        "S1_5_1",
        "S1_6_1",
        "S1_6_2",
        "S1_5_2"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_6_1",
      "nodes": [
        "S1_6_1",
        "S1_7_1",
        "S1_7_2",
        "S1_6_2"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_7_1",
      "nodes": [
        "S1_7_1",
        "S1_8_1",
        "S1_8_2",
        "S1_7_2"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_0_2",
      "nodes": [
        "S0_8_2",
        "S1_1_2",
        "S1_1_3",
        "S0_8_3"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_1_2",
      "nodes": [
        "S1_1_2",
        "S1_2_2",
        "S1_2_3",
        "S1_1_3"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_2_2",
      "nodes": [
        "S1_2_2",
        "S1_3_2",
        "S1_3_3",
        "S1_2_3"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_3_2",
      "nodes": [
        "S1_3_2",
        "S1_4_2",
        "S1_4_3",
        "S1_3_3"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_4_2",
      "nodes": [
        "S1_4_2",
        "S1_5_2",
        "S1_5_3",
        "S1_4_3"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_5_2",
      "nodes": [
        "S1_5_2",
        "S1_6_2",
        "S1_6_3",
        "S1_5_3"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_6_2",
      "nodes": [
        "S1_6_2",
        "S1_7_2",
        "S1_7_3",
        "S1_6_3"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_7_2",
      "nodes": [
        "S1_7_2",
        "S1_8_2",
        "S1_8_3",
        "S1_7_3"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_0_3",
      "nodes": [
        "S0_8_3",
        "S1_1_3",
        "S1_1_4",
        "S0_8_4"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_1_3",
      "nodes": [
        "S1_1_3",
        "S1_2_3",
        "S1_2_4",
        "S1_1_4"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_2_3",
      "nodes": [
        "S1_2_3",
        "S1_3_3",
        "S1_3_4",
        "S1_2_4"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_3_3",
      "nodes": [
        "S1_3_3",
        "S1_4_3",
        "S1_4_4",
        "S1_3_4"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_4_3",
      "nodes": [
        "S1_4_3",
        "S1_5_3",
        "S1_5_4",
        "S1_4_4"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_5_3",
      "nodes": [
        "S1_5_3",
        "S1_6_3",
        "S1_6_4",
        "S1_5_4"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_6_3",
      "nodes": [
        "S1_6_3",
        "S1_7_3",
        "S1_7_4",
        "S1_6_4"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_7_3",
      "nodes": [
        "S1_7_3",
        "S1_8_3",
        "S1_8_4",
        "S1_7_4"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_0_4",
      "nodes": [
        "S0_8_4",
        "S1_1_4",
        "S1_1_5",
        "S0_8_5"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_1_4",
      "nodes": [
        "S1_1_4",
        "S1_2_4",
        "S1_2_5",
        "S1_1_5"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_2_4",
      "nodes": [
        "S1_2_4",
        "S1_3_4",
        "S1_3_5",
        "S1_2_5"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_3_4",
      "nodes": [
        "S1_3_4",
        "S1_4_4",
        "S1_4_5",
        "S1_3_5"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_4_4",
      "nodes": [
        "S1_4_4",
        "S1_5_4",
        "S1_5_5",
        "S1_4_5"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_5_4",
      "nodes": [
        "S1_5_4",
        "S1_6_4",
        "S1_6_5",
        "S1_5_5"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_6_4",
      "nodes": [
        "S1_6_4",
        "S1_7_4",
        "S1_7_5",
        "S1_6_5"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_7_4",
      "nodes": [
        "S1_7_4",
        "S1_8_4",
        "S1_8_5",
        "S1_7_5"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_0_5",
      "nodes": [
        "S0_8_5",
        "S1_1_5",
        "S1_1_6",
        "S0_8_6"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_1_5",
      "nodes": [
        "S1_1_5",
        "S1_2_5",
        "S1_2_6",
        "S1_1_6"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_2_5",
      "nodes": [
        "S1_2_5",
        "S1_3_5",
        "S1_3_6",
        "S1_2_6"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_3_5",
      "nodes": [
        "S1_3_5",
        "S1_4_5",
        "S1_4_6",
        "S1_3_6"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_4_5",
      "nodes": [
        "S1_4_5",
        "S1_5_5",
        "S1_5_6",
        "S1_4_6"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_5_5",
      "nodes": [
        "S1_5_5",
        "S1_6_5",
        "S1_6_6",
        "S1_5_6"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_6_5",
      "nodes": [
        "S1_6_5",
        "S1_7_5",
        "S1_7_6",
        "S1_6_6"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_7_5",
      "nodes": [
        "S1_7_5",
        "S1_8_5",
        "S1_8_6",
        "S1_7_6"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_0_6",
      "nodes": [
        "S0_8_6",
        "S1_1_6",
        "S1_1_7",
        "S0_8_7"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_1_6",
      "nodes": [
        "S1_1_6",
        "S1_2_6",
        "S1_2_7",
        "S1_1_7"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_2_6",
      "nodes": [
        "S1_2_6",
        "S1_3_6",
        "S1_3_7",
        "S1_2_7"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_3_6",
      "nodes": [
        "S1_3_6",
        "S1_4_6",
        "S1_4_7",
        "S1_3_7"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_4_6",
      "nodes": [
        "S1_4_6",
        "S1_5_6",
        "S1_5_7",
        "S1_4_7"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_5_6",
      "nodes": [
        "S1_5_6",
        "S1_6_6",
        "S1_6_7",
        "S1_5_7"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_6_6",
      "nodes": [
        "S1_6_6",
        "S1_7_6",
        "S1_7_7",
        "S1_6_7"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_7_6",
      "nodes": [
        "S1_7_6",
        "S1_8_6",
        "S1_8_7",
        "S1_7_7"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_0_7",
      "nodes": [
        "S0_8_7",
        "S1_1_7",
        "S1_1_8",
        "S0_8_8"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_1_7",
      "nodes": [
        "S1_1_7",
        "S1_2_7",
        "S1_2_8",
        "S1_1_8"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_2_7",
      "nodes": [
        "S1_2_7",
        "S1_3_7",
        "S1_3_8",
        "S1_2_8"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_3_7",
      "nodes": [
        "S1_3_7",
        "S1_4_7",
        "S1_4_8",
        "S1_3_8"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_4_7",
      "nodes": [
        "S1_4_7",
        "S1_5_7",
        "S1_5_8",
        "S1_4_8"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_5_7",
      "nodes": [
        "S1_5_7",
        "S1_6_7",
        "S1_6_8",
        "S1_5_8"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_6_7",
      "nodes": [
        "S1_6_7",
        "S1_7_7",
        "S1_7_8",
        "S1_6_8"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    },
    {
      "name": "S1_7_7",
      "nodes": [
        "S1_7_7",
        "S1_8_7",
        "S1_8_8",
        "S1_7_8"
      ],
      "section": "SLAB15",
      "modifiers": [
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0,
        1.0
      ],
      "angle": 0.0
    }
  ],
  "load_cases": [
    {
      "name": "DEAD",
      "self_weight": 1.0,
      "nodal": [],
      "distributed": [],
      "point": [],
      "shell": [
        {
          "shell": "S0_0_0",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_1_0",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_2_0",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_3_0",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_4_0",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_5_0",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_6_0",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_7_0",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_0_1",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_1_1",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_2_1",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_3_1",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_4_1",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_5_1",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_6_1",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_7_1",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_0_2",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_1_2",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_2_2",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_3_2",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_4_2",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_5_2",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_6_2",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_7_2",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_0_3",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_1_3",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_2_3",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_3_3",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_4_3",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_5_3",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_6_3",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_7_3",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_0_4",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_1_4",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_2_4",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_3_4",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_4_4",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_5_4",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_6_4",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_7_4",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_0_5",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_1_5",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_2_5",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_3_5",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_4_5",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_5_5",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_6_5",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_7_5",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_0_6",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_1_6",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_2_6",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_3_6",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_4_6",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_5_6",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_6_6",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_7_6",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_0_7",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_1_7",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_2_7",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_3_7",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_4_7",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_5_7",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_6_7",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S0_7_7",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_0_0",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_1_0",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_2_0",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_3_0",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_4_0",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_5_0",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_6_0",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_7_0",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_0_1",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_1_1",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_2_1",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_3_1",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_4_1",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_5_1",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_6_1",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_7_1",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_0_2",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_1_2",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_2_2",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_3_2",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_4_2",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_5_2",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_6_2",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_7_2",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_0_3",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_1_3",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_2_3",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_3_3",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_4_3",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_5_3",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_6_3",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_7_3",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_0_4",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_1_4",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_2_4",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_3_4",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_4_4",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_5_4",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_6_4",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_7_4",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_0_5",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_1_5",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_2_5",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_3_5",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_4_5",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_5_5",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_6_5",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_7_5",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_0_6",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_1_6",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_2_6",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_3_6",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_4_6",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_5_6",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_6_6",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_7_6",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_0_7",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_1_7",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_2_7",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_3_7",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_4_7",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_5_7",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_6_7",
          "direction": "Gravity",
          "value": 1.5
        },
        {
          "shell": "S1_7_7",
          "direction": "Gravity",
          "value": 1.5
        }
      ],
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
      "distributed": [],
      "point": [],
      "shell": [
        {
          "shell": "S0_0_0",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_1_0",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_2_0",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_3_0",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_4_0",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_5_0",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_6_0",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_7_0",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_0_1",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_1_1",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_2_1",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_3_1",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_4_1",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_5_1",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_6_1",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_7_1",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_0_2",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_1_2",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_2_2",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_3_2",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_4_2",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_5_2",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_6_2",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_7_2",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_0_3",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_1_3",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_2_3",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_3_3",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_4_3",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_5_3",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_6_3",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_7_3",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_0_4",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_1_4",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_2_4",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_3_4",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_4_4",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_5_4",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_6_4",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_7_4",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_0_5",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_1_5",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_2_5",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_3_5",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_4_5",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_5_5",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_6_5",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_7_5",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_0_6",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_1_6",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_2_6",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_3_6",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_4_6",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_5_6",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_6_6",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_7_6",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_0_7",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_1_7",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_2_7",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_3_7",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_4_7",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_5_7",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_6_7",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S0_7_7",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_0_0",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_1_0",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_2_0",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_3_0",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_4_0",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_5_0",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_6_0",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_7_0",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_0_1",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_1_1",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_2_1",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_3_1",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_4_1",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_5_1",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_6_1",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_7_1",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_0_2",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_1_2",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_2_2",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_3_2",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_4_2",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_5_2",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_6_2",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_7_2",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_0_3",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_1_3",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_2_3",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_3_3",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_4_3",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_5_3",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_6_3",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_7_3",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_0_4",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_1_4",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_2_4",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_3_4",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_4_4",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_5_4",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_6_4",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_7_4",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_0_5",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_1_5",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_2_5",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_3_5",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_4_5",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_5_5",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_6_5",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_7_5",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_0_6",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_1_6",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_2_6",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_3_6",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_4_6",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_5_6",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_6_6",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_7_6",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_0_7",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_1_7",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_2_7",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_3_7",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_4_7",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_5_7",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_6_7",
          "direction": "Gravity",
          "value": 3.0
        },
        {
          "shell": "S1_7_7",
          "direction": "Gravity",
          "value": 3.0
        }
      ],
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
      "name": "ULS",
      "factors": {
        "DEAD": 1.35,
        "LIVE": 1.5
      },
      "kind": "linear",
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