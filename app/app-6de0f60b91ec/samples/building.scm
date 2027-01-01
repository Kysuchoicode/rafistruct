{
  "format": 13,
  "name": "Sample office building",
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
      "name": "B25",
      "E": 30000000.0,
      "nu": 0.2,
      "weight": 25.0,
      "fy": null,
      "fu": null,
      "fc": null,
      "fyr": null,
      "fyw": null,
      "alpha": null,
      "grade": null,
      "concrete_class": "B25",
      "rebar_grade": "CB400-V",
      "tie_grade": "CB240-T"
    }
  ],
  "sections": [
    {
      "name": "C500",
      "material": "B25",
      "A": 0.25,
      "I2": 0.005208333333333333,
      "I3": 0.005208333333333333,
      "J": 0.008802083333333334,
      "As2": 0.20833333333333334,
      "As3": 0.20833333333333334,
      "shape": "rectangle",
      "dims": {
        "depth": 0.5,
        "width": 0.5
      },
      "Wel2": 0.020833333333333332,
      "Wel3": 0.020833333333333332,
      "Wpl2": 0.03125,
      "Wpl3": 0.03125,
      "Iw": 0.0,
      "rebar": {
        "kind": "column",
        "bar_diameter": 0.022,
        "cover": 0.05,
        "n_bars_2": 4,
        "n_bars_3": 4,
        "cover_top": null,
        "cover_bottom": null,
        "top_i": null,
        "top_m": null,
        "top_j": null,
        "bottom_i": null,
        "bottom_m": null,
        "bottom_j": null,
        "tie_diameter": 0.01,
        "tie_spacing": 0.15,
        "tie_legs_2": 2,
        "tie_legs_3": 2
      },
      "source": null,
      "shear_centre": [
        0.0,
        0.0
      ],
      "I23": 0.0
    },
    {
      "name": "C300x500",
      "material": "B25",
      "A": 0.15,
      "I2": 0.001125,
      "I3": 0.0031249999999999997,
      "J": 0.0028173707999999994,
      "As2": 0.125,
      "As3": 0.125,
      "shape": "rectangle",
      "dims": {
        "depth": 0.5,
        "width": 0.3
      },
      "Wel2": 0.0075,
      "Wel3": 0.012499999999999999,
      "Wpl2": 0.01125,
      "Wpl3": 0.01875,
      "Iw": 0.0,
      "rebar": {
        "kind": "column",
        "bar_diameter": 0.022,
        "cover": 0.05,
        "n_bars_2": 4,
        "n_bars_3": 4,
        "cover_top": null,
        "cover_bottom": null,
        "top_i": null,
        "top_m": null,
        "top_j": null,
        "bottom_i": null,
        "bottom_m": null,
        "bottom_j": null,
        "tie_diameter": 0.01,
        "tie_spacing": 0.15,
        "tie_legs_2": 2,
        "tie_legs_3": 2
      },
      "source": null,
      "shear_centre": [
        0.0,
        0.0
      ],
      "I23": 0.0
    },
    {
      "name": "B300x600",
      "material": "B25",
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
      "rebar": {
        "kind": "beam",
        "bar_diameter": 0.02,
        "cover": null,
        "n_bars_2": null,
        "n_bars_3": null,
        "cover_top": 0.05,
        "cover_bottom": 0.05,
        "top_i": null,
        "top_m": null,
        "top_j": null,
        "bottom_i": null,
        "bottom_m": null,
        "bottom_j": null,
        "tie_diameter": null,
        "tie_spacing": null,
        "tie_legs_2": null,
        "tie_legs_3": null
      },
      "source": null,
      "shear_centre": [
        0.0,
        0.0
      ],
      "I23": 0.0
    },
    {
      "name": "B220x500",
      "material": "B25",
      "A": 0.11,
      "I2": 0.00044366666666666664,
      "I3": 0.0022916666666666667,
      "J": 0.0012842655911256746,
      "As2": 0.09166666666666667,
      "As3": 0.09166666666666667,
      "shape": "rectangle",
      "dims": {
        "depth": 0.5,
        "width": 0.22
      },
      "Wel2": 0.004033333333333333,
      "Wel3": 0.009166666666666667,
      "Wpl2": 0.00605,
      "Wpl3": 0.01375,
      "Iw": 0.0,
      "rebar": {
        "kind": "beam",
        "bar_diameter": 0.02,
        "cover": null,
        "n_bars_2": null,
        "n_bars_3": null,
        "cover_top": 0.05,
        "cover_bottom": 0.05,
        "top_i": null,
        "top_m": null,
        "top_j": null,
        "bottom_i": null,
        "bottom_m": null,
        "bottom_j": null,
        "tie_diameter": null,
        "tie_spacing": null,
        "tie_legs_2": null,
        "tie_legs_3": null
      },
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
      "y": 6.0,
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
      "name": "N020",
      "x": 0.0,
      "y": 11.0,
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
      "y": 6.0,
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
      "name": "N120",
      "x": 6.0,
      "y": 11.0,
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
      "x": 13.2,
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
      "x": 13.2,
      "y": 6.0,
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
      "name": "N220",
      "x": 13.2,
      "y": 11.0,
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
      "name": "N300",
      "x": 19.2,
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
      "name": "N310",
      "x": 19.2,
      "y": 6.0,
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
      "name": "N320",
      "x": 19.2,
      "y": 11.0,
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
      "z": 4.2,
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
      "y": 6.0,
      "z": 4.2,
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
      "name": "N021",
      "x": 0.0,
      "y": 11.0,
      "z": 4.2,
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
      "z": 4.2,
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
      "y": 6.0,
      "z": 4.2,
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
      "name": "N121",
      "x": 6.0,
      "y": 11.0,
      "z": 4.2,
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
      "x": 13.2,
      "y": 0.0,
      "z": 4.2,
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
      "x": 13.2,
      "y": 6.0,
      "z": 4.2,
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
      "name": "N221",
      "x": 13.2,
      "y": 11.0,
      "z": 4.2,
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
      "name": "N301",
      "x": 19.2,
      "y": 0.0,
      "z": 4.2,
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
      "name": "N311",
      "x": 19.2,
      "y": 6.0,
      "z": 4.2,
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
      "name": "N321",
      "x": 19.2,
      "y": 11.0,
      "z": 4.2,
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
      "z": 7.7,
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
      "y": 6.0,
      "z": 7.7,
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
      "name": "N022",
      "x": 0.0,
      "y": 11.0,
      "z": 7.7,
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
      "z": 7.7,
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
      "y": 6.0,
      "z": 7.7,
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
      "name": "N122",
      "x": 6.0,
      "y": 11.0,
      "z": 7.7,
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
      "x": 13.2,
      "y": 0.0,
      "z": 7.7,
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
      "x": 13.2,
      "y": 6.0,
      "z": 7.7,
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
      "name": "N222",
      "x": 13.2,
      "y": 11.0,
      "z": 7.7,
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
      "name": "N302",
      "x": 19.2,
      "y": 0.0,
      "z": 7.7,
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
      "name": "N312",
      "x": 19.2,
      "y": 6.0,
      "z": 7.7,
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
      "name": "N322",
      "x": 19.2,
      "y": 11.0,
      "z": 7.7,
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
      "name": "N003",
      "x": 0.0,
      "y": 0.0,
      "z": 11.2,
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
      "name": "N013",
      "x": 0.0,
      "y": 6.0,
      "z": 11.2,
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
      "name": "N023",
      "x": 0.0,
      "y": 11.0,
      "z": 11.2,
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
      "name": "N103",
      "x": 6.0,
      "y": 0.0,
      "z": 11.2,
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
      "name": "N113",
      "x": 6.0,
      "y": 6.0,
      "z": 11.2,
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
      "name": "N123",
      "x": 6.0,
      "y": 11.0,
      "z": 11.2,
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
      "name": "N203",
      "x": 13.2,
      "y": 0.0,
      "z": 11.2,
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
      "name": "N213",
      "x": 13.2,
      "y": 6.0,
      "z": 11.2,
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
      "name": "N223",
      "x": 13.2,
      "y": 11.0,
      "z": 11.2,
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
      "name": "N303",
      "x": 19.2,
      "y": 0.0,
      "z": 11.2,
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
      "name": "N313",
      "x": 19.2,
      "y": 6.0,
      "z": 11.2,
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
      "name": "N323",
      "x": 19.2,
      "y": 11.0,
      "z": 11.2,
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
      "name": "N004",
      "x": 0.0,
      "y": 0.0,
      "z": 14.7,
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
      "name": "N014",
      "x": 0.0,
      "y": 6.0,
      "z": 14.7,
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
      "name": "N024",
      "x": 0.0,
      "y": 11.0,
      "z": 14.7,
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
      "name": "N104",
      "x": 6.0,
      "y": 0.0,
      "z": 14.7,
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
      "name": "N114",
      "x": 6.0,
      "y": 6.0,
      "z": 14.7,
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
      "name": "N124",
      "x": 6.0,
      "y": 11.0,
      "z": 14.7,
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
      "name": "N204",
      "x": 13.2,
      "y": 0.0,
      "z": 14.7,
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
      "name": "N214",
      "x": 13.2,
      "y": 6.0,
      "z": 14.7,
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
      "name": "N224",
      "x": 13.2,
      "y": 11.0,
      "z": 14.7,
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
      "name": "N304",
      "x": 19.2,
      "y": 0.0,
      "z": 14.7,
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
      "name": "N314",
      "x": 19.2,
      "y": 6.0,
      "z": 14.7,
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
      "name": "N324",
      "x": 19.2,
      "y": 11.0,
      "z": 14.7,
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
      "name": "N005",
      "x": 0.0,
      "y": 0.0,
      "z": 18.2,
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
      "name": "N015",
      "x": 0.0,
      "y": 6.0,
      "z": 18.2,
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
      "name": "N025",
      "x": 0.0,
      "y": 11.0,
      "z": 18.2,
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
      "name": "N105",
      "x": 6.0,
      "y": 0.0,
      "z": 18.2,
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
      "name": "N115",
      "x": 6.0,
      "y": 6.0,
      "z": 18.2,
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
      "name": "N125",
      "x": 6.0,
      "y": 11.0,
      "z": 18.2,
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
      "name": "N205",
      "x": 13.2,
      "y": 0.0,
      "z": 18.2,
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
      "name": "N215",
      "x": 13.2,
      "y": 6.0,
      "z": 18.2,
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
      "name": "N225",
      "x": 13.2,
      "y": 11.0,
      "z": 18.2,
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
      "name": "M01",
      "x": 9.6,
      "y": 0.0,
      "z": 4.2,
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
      "name": "M11",
      "x": 9.6,
      "y": 6.0,
      "z": 4.2,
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
      "name": "M21",
      "x": 9.6,
      "y": 11.0,
      "z": 4.2,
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
      "name": "M02",
      "x": 9.6,
      "y": 0.0,
      "z": 7.7,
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
      "name": "M12",
      "x": 9.6,
      "y": 6.0,
      "z": 7.7,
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
      "name": "M22",
      "x": 9.6,
      "y": 11.0,
      "z": 7.7,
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
      "name": "E12",
      "x": 6.0,
      "y": -1.5,
      "z": 7.7,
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
      "name": "E22",
      "x": 13.2,
      "y": -1.5,
      "z": 7.7,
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
      "name": "M03",
      "x": 9.6,
      "y": 0.0,
      "z": 11.2,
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
      "name": "M13",
      "x": 9.6,
      "y": 6.0,
      "z": 11.2,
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
      "name": "M23",
      "x": 9.6,
      "y": 11.0,
      "z": 11.2,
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
      "name": "E13",
      "x": 6.0,
      "y": -1.5,
      "z": 11.2,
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
      "name": "E23",
      "x": 13.2,
      "y": -1.5,
      "z": 11.2,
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
      "name": "M04",
      "x": 9.6,
      "y": 0.0,
      "z": 14.7,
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
      "name": "M14",
      "x": 9.6,
      "y": 6.0,
      "z": 14.7,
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
      "name": "M24",
      "x": 9.6,
      "y": 11.0,
      "z": 14.7,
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
      "name": "E14",
      "x": 6.0,
      "y": -1.5,
      "z": 14.7,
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
      "name": "E24",
      "x": 13.2,
      "y": -1.5,
      "z": 14.7,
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
      "name": "M05",
      "x": 9.6,
      "y": 0.0,
      "z": 18.2,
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
      "name": "M15",
      "x": 9.6,
      "y": 6.0,
      "z": 18.2,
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
      "name": "M25",
      "x": 9.6,
      "y": 11.0,
      "z": 18.2,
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
      "section": "C300x500",
      "angle": 90.0,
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
      "section": "C300x500",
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
      "name": "C021",
      "node_i": "N020",
      "node_j": "N021",
      "section": "C300x500",
      "angle": 90.0,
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
      "section": "C500",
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
      "section": "C500",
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
      "name": "C121",
      "node_i": "N120",
      "node_j": "N121",
      "section": "C500",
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
      "section": "C500",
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
      "section": "C500",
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
      "name": "C221",
      "node_i": "N220",
      "node_j": "N221",
      "section": "C500",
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
      "name": "C301",
      "node_i": "N300",
      "node_j": "N301",
      "section": "C300x500",
      "angle": 90.0,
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
      "name": "C311",
      "node_i": "N310",
      "node_j": "N311",
      "section": "C300x500",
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
      "name": "C321",
      "node_i": "N320",
      "node_j": "N321",
      "section": "C300x500",
      "angle": 90.0,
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
      "section": "B300x600",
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
      "name": "BX101a",
      "node_i": "N101",
      "node_j": "M01",
      "section": "B300x600",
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
      "name": "BX101b",
      "node_i": "M01",
      "node_j": "N201",
      "section": "B300x600",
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
      "name": "BX201",
      "node_i": "N201",
      "node_j": "N301",
      "section": "B300x600",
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
      "section": "B300x600",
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
      "name": "BX111a",
      "node_i": "N111",
      "node_j": "M11",
      "section": "B300x600",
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
      "name": "BX111b",
      "node_i": "M11",
      "node_j": "N211",
      "section": "B300x600",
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
      "name": "BX211",
      "node_i": "N211",
      "node_j": "N311",
      "section": "B300x600",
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
      "name": "BX021",
      "node_i": "N021",
      "node_j": "N121",
      "section": "B300x600",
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
      "name": "BX121a",
      "node_i": "N121",
      "node_j": "M21",
      "section": "B300x600",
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
      "name": "BX121b",
      "node_i": "M21",
      "node_j": "N221",
      "section": "B300x600",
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
      "name": "BX221",
      "node_i": "N221",
      "node_j": "N321",
      "section": "B300x600",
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
      "name": "BY001",
      "node_i": "N001",
      "node_j": "N011",
      "section": "B300x600",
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
      "name": "BY011",
      "node_i": "N011",
      "node_j": "N021",
      "section": "B300x600",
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
      "name": "BY101",
      "node_i": "N101",
      "node_j": "N111",
      "section": "B300x600",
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
      "name": "BY111",
      "node_i": "N111",
      "node_j": "N121",
      "section": "B300x600",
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
      "name": "BY201",
      "node_i": "N201",
      "node_j": "N211",
      "section": "B300x600",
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
      "name": "BY211",
      "node_i": "N211",
      "node_j": "N221",
      "section": "B300x600",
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
      "name": "BY301",
      "node_i": "N301",
      "node_j": "N311",
      "section": "B300x600",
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
      "name": "BY311",
      "node_i": "N311",
      "node_j": "N321",
      "section": "B300x600",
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
      "name": "BS01",
      "node_i": "M01",
      "node_j": "M11",
      "section": "B220x500",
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
      "name": "BS11",
      "node_i": "M11",
      "node_j": "M21",
      "section": "B220x500",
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
      "section": "C300x500",
      "angle": 90.0,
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
      "section": "C300x500",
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
      "name": "C022",
      "node_i": "N021",
      "node_j": "N022",
      "section": "C300x500",
      "angle": 90.0,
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
      "section": "C500",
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
      "section": "C500",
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
      "name": "C122",
      "node_i": "N121",
      "node_j": "N122",
      "section": "C500",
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
      "section": "C500",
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
      "section": "C500",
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
      "name": "C222",
      "node_i": "N221",
      "node_j": "N222",
      "section": "C500",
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
      "name": "C302",
      "node_i": "N301",
      "node_j": "N302",
      "section": "C300x500",
      "angle": 90.0,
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
      "name": "C312",
      "node_i": "N311",
      "node_j": "N312",
      "section": "C300x500",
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
      "name": "C322",
      "node_i": "N321",
      "node_j": "N322",
      "section": "C300x500",
      "angle": 90.0,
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
      "section": "B300x600",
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
      "name": "BX102a",
      "node_i": "N102",
      "node_j": "M02",
      "section": "B300x600",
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
      "name": "BX102b",
      "node_i": "M02",
      "node_j": "N202",
      "section": "B300x600",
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
      "name": "BX202",
      "node_i": "N202",
      "node_j": "N302",
      "section": "B300x600",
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
      "section": "B300x600",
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
      "name": "BX112a",
      "node_i": "N112",
      "node_j": "M12",
      "section": "B300x600",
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
      "name": "BX112b",
      "node_i": "M12",
      "node_j": "N212",
      "section": "B300x600",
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
      "name": "BX212",
      "node_i": "N212",
      "node_j": "N312",
      "section": "B300x600",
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
      "name": "BX022",
      "node_i": "N022",
      "node_j": "N122",
      "section": "B300x600",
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
      "name": "BX122a",
      "node_i": "N122",
      "node_j": "M22",
      "section": "B300x600",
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
      "name": "BX122b",
      "node_i": "M22",
      "node_j": "N222",
      "section": "B300x600",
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
      "name": "BX222",
      "node_i": "N222",
      "node_j": "N322",
      "section": "B300x600",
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
      "name": "BY002",
      "node_i": "N002",
      "node_j": "N012",
      "section": "B300x600",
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
      "name": "BY012",
      "node_i": "N012",
      "node_j": "N022",
      "section": "B300x600",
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
      "name": "BY102",
      "node_i": "N102",
      "node_j": "N112",
      "section": "B300x600",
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
      "name": "BY112",
      "node_i": "N112",
      "node_j": "N122",
      "section": "B300x600",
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
      "name": "BY202",
      "node_i": "N202",
      "node_j": "N212",
      "section": "B300x600",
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
      "name": "BY212",
      "node_i": "N212",
      "node_j": "N222",
      "section": "B300x600",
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
      "name": "BY302",
      "node_i": "N302",
      "node_j": "N312",
      "section": "B300x600",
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
      "name": "BY312",
      "node_i": "N312",
      "node_j": "N322",
      "section": "B300x600",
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
      "name": "BS02",
      "node_i": "M02",
      "node_j": "M12",
      "section": "B220x500",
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
      "name": "BS12",
      "node_i": "M12",
      "node_j": "M22",
      "section": "B220x500",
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
      "name": "BC12",
      "node_i": "N102",
      "node_j": "E12",
      "section": "B300x600",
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
      "name": "BC22",
      "node_i": "N202",
      "node_j": "E22",
      "section": "B300x600",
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
      "name": "BE2",
      "node_i": "E12",
      "node_j": "E22",
      "section": "B220x500",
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
      "name": "C003",
      "node_i": "N002",
      "node_j": "N003",
      "section": "C300x500",
      "angle": 90.0,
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
      "name": "C013",
      "node_i": "N012",
      "node_j": "N013",
      "section": "C300x500",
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
      "name": "C023",
      "node_i": "N022",
      "node_j": "N023",
      "section": "C300x500",
      "angle": 90.0,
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
      "name": "C103",
      "node_i": "N102",
      "node_j": "N103",
      "section": "C500",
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
      "name": "C113",
      "node_i": "N112",
      "node_j": "N113",
      "section": "C500",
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
      "name": "C123",
      "node_i": "N122",
      "node_j": "N123",
      "section": "C500",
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
      "name": "C203",
      "node_i": "N202",
      "node_j": "N203",
      "section": "C500",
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
      "name": "C213",
      "node_i": "N212",
      "node_j": "N213",
      "section": "C500",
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
      "name": "C223",
      "node_i": "N222",
      "node_j": "N223",
      "section": "C500",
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
      "name": "C303",
      "node_i": "N302",
      "node_j": "N303",
      "section": "C300x500",
      "angle": 90.0,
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
      "name": "C313",
      "node_i": "N312",
      "node_j": "N313",
      "section": "C300x500",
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
      "name": "C323",
      "node_i": "N322",
      "node_j": "N323",
      "section": "C300x500",
      "angle": 90.0,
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
      "name": "BX003",
      "node_i": "N003",
      "node_j": "N103",
      "section": "B300x600",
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
      "name": "BX103a",
      "node_i": "N103",
      "node_j": "M03",
      "section": "B300x600",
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
      "name": "BX103b",
      "node_i": "M03",
      "node_j": "N203",
      "section": "B300x600",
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
      "name": "BX203",
      "node_i": "N203",
      "node_j": "N303",
      "section": "B300x600",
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
      "name": "BX013",
      "node_i": "N013",
      "node_j": "N113",
      "section": "B300x600",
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
      "name": "BX113a",
      "node_i": "N113",
      "node_j": "M13",
      "section": "B300x600",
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
      "name": "BX113b",
      "node_i": "M13",
      "node_j": "N213",
      "section": "B300x600",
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
      "name": "BX213",
      "node_i": "N213",
      "node_j": "N313",
      "section": "B300x600",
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
      "name": "BX023",
      "node_i": "N023",
      "node_j": "N123",
      "section": "B300x600",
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
      "name": "BX123a",
      "node_i": "N123",
      "node_j": "M23",
      "section": "B300x600",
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
      "name": "BX123b",
      "node_i": "M23",
      "node_j": "N223",
      "section": "B300x600",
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
      "name": "BX223",
      "node_i": "N223",
      "node_j": "N323",
      "section": "B300x600",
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
      "name": "BY003",
      "node_i": "N003",
      "node_j": "N013",
      "section": "B300x600",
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
      "name": "BY013",
      "node_i": "N013",
      "node_j": "N023",
      "section": "B300x600",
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
      "name": "BY103",
      "node_i": "N103",
      "node_j": "N113",
      "section": "B300x600",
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
      "name": "BY113",
      "node_i": "N113",
      "node_j": "N123",
      "section": "B300x600",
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
      "name": "BY203",
      "node_i": "N203",
      "node_j": "N213",
      "section": "B300x600",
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
      "name": "BY213",
      "node_i": "N213",
      "node_j": "N223",
      "section": "B300x600",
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
      "name": "BY303",
      "node_i": "N303",
      "node_j": "N313",
      "section": "B300x600",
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
      "name": "BY313",
      "node_i": "N313",
      "node_j": "N323",
      "section": "B300x600",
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
      "name": "BS03",
      "node_i": "M03",
      "node_j": "M13",
      "section": "B220x500",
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
      "name": "BS13",
      "node_i": "M13",
      "node_j": "M23",
      "section": "B220x500",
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
      "name": "BC13",
      "node_i": "N103",
      "node_j": "E13",
      "section": "B300x600",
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
      "name": "BC23",
      "node_i": "N203",
      "node_j": "E23",
      "section": "B300x600",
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
      "name": "BE3",
      "node_i": "E13",
      "node_j": "E23",
      "section": "B220x500",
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
      "name": "C004",
      "node_i": "N003",
      "node_j": "N004",
      "section": "C300x500",
      "angle": 90.0,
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
      "name": "C014",
      "node_i": "N013",
      "node_j": "N014",
      "section": "C300x500",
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
      "name": "C024",
      "node_i": "N023",
      "node_j": "N024",
      "section": "C300x500",
      "angle": 90.0,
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
      "name": "C104",
      "node_i": "N103",
      "node_j": "N104",
      "section": "C500",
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
      "name": "C114",
      "node_i": "N113",
      "node_j": "N114",
      "section": "C500",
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
      "name": "C124",
      "node_i": "N123",
      "node_j": "N124",
      "section": "C500",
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
      "name": "C204",
      "node_i": "N203",
      "node_j": "N204",
      "section": "C500",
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
      "name": "C214",
      "node_i": "N213",
      "node_j": "N214",
      "section": "C500",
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
      "name": "C224",
      "node_i": "N223",
      "node_j": "N224",
      "section": "C500",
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
      "name": "C304",
      "node_i": "N303",
      "node_j": "N304",
      "section": "C300x500",
      "angle": 90.0,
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
      "name": "C314",
      "node_i": "N313",
      "node_j": "N314",
      "section": "C300x500",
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
      "name": "C324",
      "node_i": "N323",
      "node_j": "N324",
      "section": "C300x500",
      "angle": 90.0,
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
      "name": "BX004",
      "node_i": "N004",
      "node_j": "N104",
      "section": "B300x600",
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
      "name": "BX104a",
      "node_i": "N104",
      "node_j": "M04",
      "section": "B300x600",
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
      "name": "BX104b",
      "node_i": "M04",
      "node_j": "N204",
      "section": "B300x600",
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
      "name": "BX204",
      "node_i": "N204",
      "node_j": "N304",
      "section": "B300x600",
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
      "name": "BX014",
      "node_i": "N014",
      "node_j": "N114",
      "section": "B300x600",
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
      "name": "BX114a",
      "node_i": "N114",
      "node_j": "M14",
      "section": "B300x600",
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
      "name": "BX114b",
      "node_i": "M14",
      "node_j": "N214",
      "section": "B300x600",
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
      "name": "BX214",
      "node_i": "N214",
      "node_j": "N314",
      "section": "B300x600",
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
      "name": "BX024",
      "node_i": "N024",
      "node_j": "N124",
      "section": "B300x600",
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
      "name": "BX124a",
      "node_i": "N124",
      "node_j": "M24",
      "section": "B300x600",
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
      "name": "BX124b",
      "node_i": "M24",
      "node_j": "N224",
      "section": "B300x600",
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
      "name": "BX224",
      "node_i": "N224",
      "node_j": "N324",
      "section": "B300x600",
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
      "name": "BY004",
      "node_i": "N004",
      "node_j": "N014",
      "section": "B300x600",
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
      "name": "BY014",
      "node_i": "N014",
      "node_j": "N024",
      "section": "B300x600",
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
      "name": "BY104",
      "node_i": "N104",
      "node_j": "N114",
      "section": "B300x600",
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
      "name": "BY114",
      "node_i": "N114",
      "node_j": "N124",
      "section": "B300x600",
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
      "name": "BY204",
      "node_i": "N204",
      "node_j": "N214",
      "section": "B300x600",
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
      "name": "BY214",
      "node_i": "N214",
      "node_j": "N224",
      "section": "B300x600",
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
      "name": "BY304",
      "node_i": "N304",
      "node_j": "N314",
      "section": "B300x600",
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
      "name": "BY314",
      "node_i": "N314",
      "node_j": "N324",
      "section": "B300x600",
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
      "name": "BS04",
      "node_i": "M04",
      "node_j": "M14",
      "section": "B220x500",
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
      "name": "BS14",
      "node_i": "M14",
      "node_j": "M24",
      "section": "B220x500",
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
      "name": "BC14",
      "node_i": "N104",
      "node_j": "E14",
      "section": "B300x600",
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
      "name": "BC24",
      "node_i": "N204",
      "node_j": "E24",
      "section": "B300x600",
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
      "name": "BE4",
      "node_i": "E14",
      "node_j": "E24",
      "section": "B220x500",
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
      "name": "C005",
      "node_i": "N004",
      "node_j": "N005",
      "section": "C300x500",
      "angle": 90.0,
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
      "name": "C015",
      "node_i": "N014",
      "node_j": "N015",
      "section": "C300x500",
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
      "name": "C025",
      "node_i": "N024",
      "node_j": "N025",
      "section": "C300x500",
      "angle": 90.0,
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
      "name": "C105",
      "node_i": "N104",
      "node_j": "N105",
      "section": "C500",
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
      "name": "C115",
      "node_i": "N114",
      "node_j": "N115",
      "section": "C500",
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
      "name": "C125",
      "node_i": "N124",
      "node_j": "N125",
      "section": "C500",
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
      "name": "C205",
      "node_i": "N204",
      "node_j": "N205",
      "section": "C500",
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
      "name": "C215",
      "node_i": "N214",
      "node_j": "N215",
      "section": "C500",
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
      "name": "C225",
      "node_i": "N224",
      "node_j": "N225",
      "section": "C500",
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
      "name": "BX005",
      "node_i": "N005",
      "node_j": "N105",
      "section": "B300x600",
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
      "name": "BX105a",
      "node_i": "N105",
      "node_j": "M05",
      "section": "B300x600",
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
      "name": "BX105b",
      "node_i": "M05",
      "node_j": "N205",
      "section": "B300x600",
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
      "name": "BX015",
      "node_i": "N015",
      "node_j": "N115",
      "section": "B300x600",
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
      "name": "BX115a",
      "node_i": "N115",
      "node_j": "M15",
      "section": "B300x600",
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
      "name": "BX115b",
      "node_i": "M15",
      "node_j": "N215",
      "section": "B300x600",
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
      "name": "BX025",
      "node_i": "N025",
      "node_j": "N125",
      "section": "B300x600",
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
      "name": "BX125a",
      "node_i": "N125",
      "node_j": "M25",
      "section": "B300x600",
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
      "name": "BX125b",
      "node_i": "M25",
      "node_j": "N225",
      "section": "B300x600",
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
      "name": "BY005",
      "node_i": "N005",
      "node_j": "N015",
      "section": "B300x600",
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
      "name": "BY015",
      "node_i": "N015",
      "node_j": "N025",
      "section": "B300x600",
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
      "name": "BY105",
      "node_i": "N105",
      "node_j": "N115",
      "section": "B300x600",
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
      "name": "BY115",
      "node_i": "N115",
      "node_j": "N125",
      "section": "B300x600",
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
      "name": "BY205",
      "node_i": "N205",
      "node_j": "N215",
      "section": "B300x600",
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
      "name": "BY215",
      "node_i": "N215",
      "node_j": "N225",
      "section": "B300x600",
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
      "name": "BS05",
      "node_i": "M05",
      "node_j": "M15",
      "section": "B220x500",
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
      "name": "BS15",
      "node_i": "M15",
      "node_j": "M25",
      "section": "B220x500",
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
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BX001",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY101",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BY101",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX011",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX011",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BY001",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY001",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BX101a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX101a",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS01",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.3,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BS01",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.3,
          "end": 0.7000000000000001,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS01",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.7000000000000001,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX111a",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX111a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BY101",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.7,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY101",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.29999999999999993,
          "end": 0.7,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY101",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.29999999999999993,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX101b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX101b",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY201",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.3,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BY201",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.3,
          "end": 0.7000000000000001,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY201",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.7000000000000001,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX111b",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX111b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BS01",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.7,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS01",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.29999999999999993,
          "end": 0.7,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS01",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.29999999999999993,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX201",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BX201",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY301",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BY301",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX211",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX211",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BY201",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY201",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BX011",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.4166666666666667,
          "relative": true,
          "value_end": 7.5
        },
        {
          "frame": "BX011",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.4166666666666667,
          "end": 0.5833333333333334,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX011",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.5833333333333334,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY111",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 7.5
        },
        {
          "frame": "BY111",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX021",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.5833333333333333,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX021",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.41666666666666663,
          "end": 0.5833333333333333,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX021",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.41666666666666663,
          "relative": true,
          "value_end": 7.5
        },
        {
          "frame": "BY011",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY011",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 7.5
        },
        {
          "frame": "BX111a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX111a",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS11",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BS11",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS11",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX121a",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX121a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BY111",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY111",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY111",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX111b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX111b",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY211",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BY211",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY211",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX121b",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX121b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BS11",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS11",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS11",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX002",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BX002",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY102",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BY102",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX012",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX012",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BY002",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY002",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BX102a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX102a",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS02",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.3,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BS02",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.3,
          "end": 0.7000000000000001,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS02",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.7000000000000001,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX112a",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX112a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BY102",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.7,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY102",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.29999999999999993,
          "end": 0.7,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY102",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.29999999999999993,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BC12",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.25
        },
        {
          "frame": "BC12",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BE2",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.10416666666666667,
          "relative": true,
          "value_end": 2.25
        },
        {
          "frame": "BE2",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.10416666666666667,
          "end": 0.8958333333333334,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BE2",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.8958333333333334,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BC22",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BC22",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.25
        },
        {
          "frame": "BX102b",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.7916666666666666,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX102b",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.0,
          "end": 0.7916666666666666,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX102a",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.20833333333333337,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX102a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.20833333333333337,
          "relative": true,
          "value_end": 2.25
        },
        {
          "frame": "BX102b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX102b",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY202",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.3,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BY202",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.3,
          "end": 0.7000000000000001,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY202",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.7000000000000001,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX112b",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX112b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BS02",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.7,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS02",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.29999999999999993,
          "end": 0.7,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS02",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.29999999999999993,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX202",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BX202",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY302",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BY302",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX212",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX212",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BY202",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY202",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BX012",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.4166666666666667,
          "relative": true,
          "value_end": 7.5
        },
        {
          "frame": "BX012",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.4166666666666667,
          "end": 0.5833333333333334,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX012",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.5833333333333334,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY112",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 7.5
        },
        {
          "frame": "BY112",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX022",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.5833333333333333,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX022",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.41666666666666663,
          "end": 0.5833333333333333,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX022",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.41666666666666663,
          "relative": true,
          "value_end": 7.5
        },
        {
          "frame": "BY012",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY012",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 7.5
        },
        {
          "frame": "BX112a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX112a",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS12",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BS12",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS12",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX122a",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX122a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BY112",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY112",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY112",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX112b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX112b",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY212",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BY212",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY212",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX122b",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX122b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BS12",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS12",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS12",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX003",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BX003",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY103",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BY103",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX013",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX013",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BY003",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY003",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BX103a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX103a",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS03",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.3,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BS03",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.3,
          "end": 0.7000000000000001,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS03",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.7000000000000001,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX113a",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX113a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BY103",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.7,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY103",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.29999999999999993,
          "end": 0.7,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY103",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.29999999999999993,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BC13",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.25
        },
        {
          "frame": "BC13",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BE3",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.10416666666666667,
          "relative": true,
          "value_end": 2.25
        },
        {
          "frame": "BE3",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.10416666666666667,
          "end": 0.8958333333333334,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BE3",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.8958333333333334,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BC23",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BC23",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.25
        },
        {
          "frame": "BX103b",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.7916666666666666,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX103b",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.0,
          "end": 0.7916666666666666,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX103a",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.20833333333333337,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX103a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.20833333333333337,
          "relative": true,
          "value_end": 2.25
        },
        {
          "frame": "BX103b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX103b",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY203",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.3,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BY203",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.3,
          "end": 0.7000000000000001,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY203",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.7000000000000001,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX113b",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX113b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BS03",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.7,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS03",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.29999999999999993,
          "end": 0.7,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS03",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.29999999999999993,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX203",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BX203",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY303",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BY303",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX213",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX213",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BY203",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY203",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BX013",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.4166666666666667,
          "relative": true,
          "value_end": 7.5
        },
        {
          "frame": "BX013",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.4166666666666667,
          "end": 0.5833333333333334,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX013",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.5833333333333334,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY113",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 7.5
        },
        {
          "frame": "BY113",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX023",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.5833333333333333,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX023",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.41666666666666663,
          "end": 0.5833333333333333,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX023",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.41666666666666663,
          "relative": true,
          "value_end": 7.5
        },
        {
          "frame": "BY013",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY013",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 7.5
        },
        {
          "frame": "BX113a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX113a",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS13",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BS13",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS13",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX123a",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX123a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BY113",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY113",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY113",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX113b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX113b",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY213",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BY213",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY213",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX123b",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX123b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BS13",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS13",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS13",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX004",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BX004",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY104",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BY104",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX014",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX014",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BY004",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY004",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BX104a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX104a",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS04",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.3,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BS04",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.3,
          "end": 0.7000000000000001,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS04",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.7000000000000001,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX114a",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX114a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BY104",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.7,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY104",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.29999999999999993,
          "end": 0.7,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY104",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.29999999999999993,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BC14",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.25
        },
        {
          "frame": "BC14",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BE4",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.10416666666666667,
          "relative": true,
          "value_end": 2.25
        },
        {
          "frame": "BE4",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.10416666666666667,
          "end": 0.8958333333333334,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BE4",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.8958333333333334,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BC24",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BC24",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.25
        },
        {
          "frame": "BX104b",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.7916666666666666,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX104b",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.0,
          "end": 0.7916666666666666,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX104a",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.20833333333333337,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX104a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.20833333333333337,
          "relative": true,
          "value_end": 2.25
        },
        {
          "frame": "BX104b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX104b",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY204",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.3,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BY204",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.3,
          "end": 0.7000000000000001,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY204",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.7000000000000001,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX114b",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX114b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BS04",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.7,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS04",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.29999999999999993,
          "end": 0.7,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS04",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.29999999999999993,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX204",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BX204",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY304",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BY304",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX214",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX214",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BY204",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY204",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BX014",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.4166666666666667,
          "relative": true,
          "value_end": 7.5
        },
        {
          "frame": "BX014",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.4166666666666667,
          "end": 0.5833333333333334,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX014",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.5833333333333334,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY114",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 7.5
        },
        {
          "frame": "BY114",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX024",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.5833333333333333,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX024",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.41666666666666663,
          "end": 0.5833333333333333,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX024",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.41666666666666663,
          "relative": true,
          "value_end": 7.5
        },
        {
          "frame": "BY014",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY014",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 7.5
        },
        {
          "frame": "BX114a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX114a",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS14",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BS14",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS14",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX124a",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX124a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BY114",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY114",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY114",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX114b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX114b",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY214",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BY214",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY214",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX124b",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX124b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BS14",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS14",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS14",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX005",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BX005",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY105",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BY105",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX015",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX015",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BY005",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY005",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BX105a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX105a",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS05",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.3,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BS05",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.3,
          "end": 0.7000000000000001,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS05",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.7000000000000001,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX115a",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX115a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BY105",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.7,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY105",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.29999999999999993,
          "end": 0.7,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY105",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.29999999999999993,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX105b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX105b",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY205",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.3,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BY205",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.3,
          "end": 0.7000000000000001,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY205",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.7000000000000001,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX115b",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX115b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BS05",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.7,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS05",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.29999999999999993,
          "end": 0.7,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS05",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.29999999999999993,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX015",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.4166666666666667,
          "relative": true,
          "value_end": 7.5
        },
        {
          "frame": "BX015",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.4166666666666667,
          "end": 0.5833333333333334,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX015",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.5833333333333334,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY115",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 7.5
        },
        {
          "frame": "BY115",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX025",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.5833333333333333,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX025",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.41666666666666663,
          "end": 0.5833333333333333,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX025",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.41666666666666663,
          "relative": true,
          "value_end": 7.5
        },
        {
          "frame": "BY015",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY015",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 7.5
        },
        {
          "frame": "BX115a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX115a",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS15",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BS15",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS15",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX125a",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX125a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BY115",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY115",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY115",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX115b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX115b",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY215",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BY215",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY215",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX125b",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX125b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BS15",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS15",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS15",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 5.3999999999999995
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
      "action": {
        "type": "permanent",
        "gamma_f": 1.1,
        "gamma_fav": 0.9,
        "group": null,
        "reduced": null
      },
      "action_en1990": null,
      "action_asce7": null
    },
    {
      "name": "FINISH",
      "self_weight": 0.0,
      "nodal": [],
      "distributed": [
        {
          "frame": "BX001",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 4.5
        },
        {
          "frame": "BX001",
          "direction": "Gravity",
          "value": 4.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY101",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 4.5
        },
        {
          "frame": "BY101",
          "direction": "Gravity",
          "value": 4.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX011",
          "direction": "Gravity",
          "value": 4.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX011",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 4.5
        },
        {
          "frame": "BY001",
          "direction": "Gravity",
          "value": 4.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY001",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 4.5
        },
        {
          "frame": "BX101a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BX101a",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS01",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.3,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BS01",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.3,
          "end": 0.7000000000000001,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS01",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.7000000000000001,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX111a",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX111a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BY101",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.7,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY101",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.29999999999999993,
          "end": 0.7,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY101",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.29999999999999993,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BX101b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BX101b",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY201",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.3,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BY201",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.3,
          "end": 0.7000000000000001,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY201",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.7000000000000001,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX111b",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX111b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BS01",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.7,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS01",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.29999999999999993,
          "end": 0.7,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS01",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.29999999999999993,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BX201",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 4.5
        },
        {
          "frame": "BX201",
          "direction": "Gravity",
          "value": 4.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY301",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 4.5
        },
        {
          "frame": "BY301",
          "direction": "Gravity",
          "value": 4.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX211",
          "direction": "Gravity",
          "value": 4.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX211",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 4.5
        },
        {
          "frame": "BY201",
          "direction": "Gravity",
          "value": 4.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY201",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 4.5
        },
        {
          "frame": "BX011",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.4166666666666667,
          "relative": true,
          "value_end": 3.75
        },
        {
          "frame": "BX011",
          "direction": "Gravity",
          "value": 3.75,
          "start": 0.4166666666666667,
          "end": 0.5833333333333334,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX011",
          "direction": "Gravity",
          "value": 3.75,
          "start": 0.5833333333333334,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY111",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 3.75
        },
        {
          "frame": "BY111",
          "direction": "Gravity",
          "value": 3.75,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX021",
          "direction": "Gravity",
          "value": 3.75,
          "start": 0.5833333333333333,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX021",
          "direction": "Gravity",
          "value": 3.75,
          "start": 0.41666666666666663,
          "end": 0.5833333333333333,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX021",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.41666666666666663,
          "relative": true,
          "value_end": 3.75
        },
        {
          "frame": "BY011",
          "direction": "Gravity",
          "value": 3.75,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY011",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 3.75
        },
        {
          "frame": "BX111a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BX111a",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS11",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BS11",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS11",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX121a",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX121a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BY111",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY111",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY111",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BX111b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BX111b",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY211",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BY211",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY211",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX121b",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX121b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BS11",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS11",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS11",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BX002",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 4.5
        },
        {
          "frame": "BX002",
          "direction": "Gravity",
          "value": 4.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY102",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 4.5
        },
        {
          "frame": "BY102",
          "direction": "Gravity",
          "value": 4.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX012",
          "direction": "Gravity",
          "value": 4.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX012",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 4.5
        },
        {
          "frame": "BY002",
          "direction": "Gravity",
          "value": 4.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY002",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 4.5
        },
        {
          "frame": "BX102a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BX102a",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS02",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.3,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BS02",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.3,
          "end": 0.7000000000000001,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS02",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.7000000000000001,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX112a",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX112a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BY102",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.7,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY102",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.29999999999999993,
          "end": 0.7,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY102",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.29999999999999993,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BC12",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.125
        },
        {
          "frame": "BC12",
          "direction": "Gravity",
          "value": 1.125,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BE2",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.10416666666666667,
          "relative": true,
          "value_end": 1.125
        },
        {
          "frame": "BE2",
          "direction": "Gravity",
          "value": 1.125,
          "start": 0.10416666666666667,
          "end": 0.8958333333333334,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BE2",
          "direction": "Gravity",
          "value": 1.125,
          "start": 0.8958333333333334,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BC22",
          "direction": "Gravity",
          "value": 1.125,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BC22",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.125
        },
        {
          "frame": "BX102b",
          "direction": "Gravity",
          "value": 1.125,
          "start": 0.7916666666666666,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX102b",
          "direction": "Gravity",
          "value": 1.125,
          "start": 0.0,
          "end": 0.7916666666666666,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX102a",
          "direction": "Gravity",
          "value": 1.125,
          "start": 0.20833333333333337,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX102a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.20833333333333337,
          "relative": true,
          "value_end": 1.125
        },
        {
          "frame": "BX102b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BX102b",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY202",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.3,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BY202",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.3,
          "end": 0.7000000000000001,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY202",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.7000000000000001,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX112b",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX112b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BS02",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.7,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS02",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.29999999999999993,
          "end": 0.7,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS02",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.29999999999999993,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BX202",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 4.5
        },
        {
          "frame": "BX202",
          "direction": "Gravity",
          "value": 4.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY302",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 4.5
        },
        {
          "frame": "BY302",
          "direction": "Gravity",
          "value": 4.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX212",
          "direction": "Gravity",
          "value": 4.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX212",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 4.5
        },
        {
          "frame": "BY202",
          "direction": "Gravity",
          "value": 4.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY202",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 4.5
        },
        {
          "frame": "BX012",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.4166666666666667,
          "relative": true,
          "value_end": 3.75
        },
        {
          "frame": "BX012",
          "direction": "Gravity",
          "value": 3.75,
          "start": 0.4166666666666667,
          "end": 0.5833333333333334,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX012",
          "direction": "Gravity",
          "value": 3.75,
          "start": 0.5833333333333334,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY112",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 3.75
        },
        {
          "frame": "BY112",
          "direction": "Gravity",
          "value": 3.75,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX022",
          "direction": "Gravity",
          "value": 3.75,
          "start": 0.5833333333333333,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX022",
          "direction": "Gravity",
          "value": 3.75,
          "start": 0.41666666666666663,
          "end": 0.5833333333333333,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX022",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.41666666666666663,
          "relative": true,
          "value_end": 3.75
        },
        {
          "frame": "BY012",
          "direction": "Gravity",
          "value": 3.75,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY012",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 3.75
        },
        {
          "frame": "BX112a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BX112a",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS12",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BS12",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS12",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX122a",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX122a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BY112",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY112",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY112",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BX112b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BX112b",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY212",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BY212",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY212",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX122b",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX122b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BS12",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS12",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS12",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BX003",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 4.5
        },
        {
          "frame": "BX003",
          "direction": "Gravity",
          "value": 4.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY103",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 4.5
        },
        {
          "frame": "BY103",
          "direction": "Gravity",
          "value": 4.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX013",
          "direction": "Gravity",
          "value": 4.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX013",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 4.5
        },
        {
          "frame": "BY003",
          "direction": "Gravity",
          "value": 4.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY003",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 4.5
        },
        {
          "frame": "BX103a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BX103a",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS03",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.3,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BS03",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.3,
          "end": 0.7000000000000001,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS03",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.7000000000000001,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX113a",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX113a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BY103",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.7,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY103",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.29999999999999993,
          "end": 0.7,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY103",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.29999999999999993,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BC13",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.125
        },
        {
          "frame": "BC13",
          "direction": "Gravity",
          "value": 1.125,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BE3",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.10416666666666667,
          "relative": true,
          "value_end": 1.125
        },
        {
          "frame": "BE3",
          "direction": "Gravity",
          "value": 1.125,
          "start": 0.10416666666666667,
          "end": 0.8958333333333334,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BE3",
          "direction": "Gravity",
          "value": 1.125,
          "start": 0.8958333333333334,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BC23",
          "direction": "Gravity",
          "value": 1.125,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BC23",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.125
        },
        {
          "frame": "BX103b",
          "direction": "Gravity",
          "value": 1.125,
          "start": 0.7916666666666666,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX103b",
          "direction": "Gravity",
          "value": 1.125,
          "start": 0.0,
          "end": 0.7916666666666666,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX103a",
          "direction": "Gravity",
          "value": 1.125,
          "start": 0.20833333333333337,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX103a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.20833333333333337,
          "relative": true,
          "value_end": 1.125
        },
        {
          "frame": "BX103b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BX103b",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY203",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.3,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BY203",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.3,
          "end": 0.7000000000000001,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY203",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.7000000000000001,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX113b",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX113b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BS03",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.7,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS03",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.29999999999999993,
          "end": 0.7,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS03",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.29999999999999993,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BX203",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 4.5
        },
        {
          "frame": "BX203",
          "direction": "Gravity",
          "value": 4.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY303",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 4.5
        },
        {
          "frame": "BY303",
          "direction": "Gravity",
          "value": 4.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX213",
          "direction": "Gravity",
          "value": 4.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX213",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 4.5
        },
        {
          "frame": "BY203",
          "direction": "Gravity",
          "value": 4.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY203",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 4.5
        },
        {
          "frame": "BX013",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.4166666666666667,
          "relative": true,
          "value_end": 3.75
        },
        {
          "frame": "BX013",
          "direction": "Gravity",
          "value": 3.75,
          "start": 0.4166666666666667,
          "end": 0.5833333333333334,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX013",
          "direction": "Gravity",
          "value": 3.75,
          "start": 0.5833333333333334,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY113",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 3.75
        },
        {
          "frame": "BY113",
          "direction": "Gravity",
          "value": 3.75,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX023",
          "direction": "Gravity",
          "value": 3.75,
          "start": 0.5833333333333333,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX023",
          "direction": "Gravity",
          "value": 3.75,
          "start": 0.41666666666666663,
          "end": 0.5833333333333333,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX023",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.41666666666666663,
          "relative": true,
          "value_end": 3.75
        },
        {
          "frame": "BY013",
          "direction": "Gravity",
          "value": 3.75,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY013",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 3.75
        },
        {
          "frame": "BX113a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BX113a",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS13",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BS13",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS13",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX123a",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX123a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BY113",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY113",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY113",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BX113b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BX113b",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY213",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BY213",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY213",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX123b",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX123b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BS13",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS13",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS13",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BX004",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 4.5
        },
        {
          "frame": "BX004",
          "direction": "Gravity",
          "value": 4.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY104",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 4.5
        },
        {
          "frame": "BY104",
          "direction": "Gravity",
          "value": 4.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX014",
          "direction": "Gravity",
          "value": 4.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX014",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 4.5
        },
        {
          "frame": "BY004",
          "direction": "Gravity",
          "value": 4.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY004",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 4.5
        },
        {
          "frame": "BX104a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BX104a",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS04",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.3,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BS04",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.3,
          "end": 0.7000000000000001,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS04",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.7000000000000001,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX114a",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX114a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BY104",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.7,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY104",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.29999999999999993,
          "end": 0.7,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY104",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.29999999999999993,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BC14",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.125
        },
        {
          "frame": "BC14",
          "direction": "Gravity",
          "value": 1.125,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BE4",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.10416666666666667,
          "relative": true,
          "value_end": 1.125
        },
        {
          "frame": "BE4",
          "direction": "Gravity",
          "value": 1.125,
          "start": 0.10416666666666667,
          "end": 0.8958333333333334,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BE4",
          "direction": "Gravity",
          "value": 1.125,
          "start": 0.8958333333333334,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BC24",
          "direction": "Gravity",
          "value": 1.125,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BC24",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.125
        },
        {
          "frame": "BX104b",
          "direction": "Gravity",
          "value": 1.125,
          "start": 0.7916666666666666,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX104b",
          "direction": "Gravity",
          "value": 1.125,
          "start": 0.0,
          "end": 0.7916666666666666,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX104a",
          "direction": "Gravity",
          "value": 1.125,
          "start": 0.20833333333333337,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX104a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.20833333333333337,
          "relative": true,
          "value_end": 1.125
        },
        {
          "frame": "BX104b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BX104b",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY204",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.3,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BY204",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.3,
          "end": 0.7000000000000001,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY204",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.7000000000000001,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX114b",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX114b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BS04",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.7,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS04",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.29999999999999993,
          "end": 0.7,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS04",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.29999999999999993,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BX204",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 4.5
        },
        {
          "frame": "BX204",
          "direction": "Gravity",
          "value": 4.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY304",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 4.5
        },
        {
          "frame": "BY304",
          "direction": "Gravity",
          "value": 4.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX214",
          "direction": "Gravity",
          "value": 4.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX214",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 4.5
        },
        {
          "frame": "BY204",
          "direction": "Gravity",
          "value": 4.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY204",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 4.5
        },
        {
          "frame": "BX014",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.4166666666666667,
          "relative": true,
          "value_end": 3.75
        },
        {
          "frame": "BX014",
          "direction": "Gravity",
          "value": 3.75,
          "start": 0.4166666666666667,
          "end": 0.5833333333333334,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX014",
          "direction": "Gravity",
          "value": 3.75,
          "start": 0.5833333333333334,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY114",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 3.75
        },
        {
          "frame": "BY114",
          "direction": "Gravity",
          "value": 3.75,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX024",
          "direction": "Gravity",
          "value": 3.75,
          "start": 0.5833333333333333,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX024",
          "direction": "Gravity",
          "value": 3.75,
          "start": 0.41666666666666663,
          "end": 0.5833333333333333,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX024",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.41666666666666663,
          "relative": true,
          "value_end": 3.75
        },
        {
          "frame": "BY014",
          "direction": "Gravity",
          "value": 3.75,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY014",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 3.75
        },
        {
          "frame": "BX114a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BX114a",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS14",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BS14",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS14",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX124a",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX124a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BY114",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY114",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY114",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BX114b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BX114b",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY214",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BY214",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY214",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX124b",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX124b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BS14",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS14",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS14",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BX005",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 4.5
        },
        {
          "frame": "BX005",
          "direction": "Gravity",
          "value": 4.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY105",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 4.5
        },
        {
          "frame": "BY105",
          "direction": "Gravity",
          "value": 4.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX015",
          "direction": "Gravity",
          "value": 4.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX015",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 4.5
        },
        {
          "frame": "BY005",
          "direction": "Gravity",
          "value": 4.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY005",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 4.5
        },
        {
          "frame": "BX105a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BX105a",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS05",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.3,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BS05",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.3,
          "end": 0.7000000000000001,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS05",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.7000000000000001,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX115a",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX115a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BY105",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.7,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY105",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.29999999999999993,
          "end": 0.7,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY105",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.29999999999999993,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BX105b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BX105b",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY205",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.3,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BY205",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.3,
          "end": 0.7000000000000001,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY205",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.7000000000000001,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX115b",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX115b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BS05",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.7,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS05",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.29999999999999993,
          "end": 0.7,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS05",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.29999999999999993,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BX015",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.4166666666666667,
          "relative": true,
          "value_end": 3.75
        },
        {
          "frame": "BX015",
          "direction": "Gravity",
          "value": 3.75,
          "start": 0.4166666666666667,
          "end": 0.5833333333333334,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX015",
          "direction": "Gravity",
          "value": 3.75,
          "start": 0.5833333333333334,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY115",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 3.75
        },
        {
          "frame": "BY115",
          "direction": "Gravity",
          "value": 3.75,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX025",
          "direction": "Gravity",
          "value": 3.75,
          "start": 0.5833333333333333,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX025",
          "direction": "Gravity",
          "value": 3.75,
          "start": 0.41666666666666663,
          "end": 0.5833333333333333,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX025",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.41666666666666663,
          "relative": true,
          "value_end": 3.75
        },
        {
          "frame": "BY015",
          "direction": "Gravity",
          "value": 3.75,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY015",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 3.75
        },
        {
          "frame": "BX115a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BX115a",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS15",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BS15",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS15",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX125a",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX125a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BY115",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY115",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY115",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BX115b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BX115b",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY215",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BY215",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY215",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX125b",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX125b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.6999999999999997
        },
        {
          "frame": "BS15",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS15",
          "direction": "Gravity",
          "value": 2.6999999999999997,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS15",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 2.6999999999999997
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
      "action": {
        "type": "permanent",
        "gamma_f": 1.3,
        "gamma_fav": 0.9,
        "group": null,
        "reduced": null
      },
      "action_en1990": null,
      "action_asce7": null
    },
    {
      "name": "WALL",
      "self_weight": 0.0,
      "nodal": [],
      "distributed": [
        {
          "frame": "BX001",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX101a",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX101b",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX201",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX021",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX121a",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX121b",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX221",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY001",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY011",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY301",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY311",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX002",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX102a",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX102b",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX202",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX022",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX122a",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX122b",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX222",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY002",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY012",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY302",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY312",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX003",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX103a",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX103b",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX203",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX023",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX123a",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX123b",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX223",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY003",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY013",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY303",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY313",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX004",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX104a",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX104b",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX024",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX124a",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX124b",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY004",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY014",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY204",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.0,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY214",
          "direction": "Gravity",
          "value": 9.0,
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
      "action": {
        "type": "permanent",
        "gamma_f": 1.1,
        "gamma_fav": 0.9,
        "group": null,
        "reduced": null
      },
      "action_en1990": null,
      "action_asce7": null
    },
    {
      "name": "PARTITION",
      "self_weight": 0.0,
      "nodal": [],
      "distributed": [
        {
          "frame": "BX001",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 3.0
        },
        {
          "frame": "BX001",
          "direction": "Gravity",
          "value": 3.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY101",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 3.0
        },
        {
          "frame": "BY101",
          "direction": "Gravity",
          "value": 3.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX011",
          "direction": "Gravity",
          "value": 3.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX011",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 3.0
        },
        {
          "frame": "BY001",
          "direction": "Gravity",
          "value": 3.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY001",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 3.0
        },
        {
          "frame": "BX101a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BX101a",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS01",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.3,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BS01",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.3,
          "end": 0.7000000000000001,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS01",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.7000000000000001,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX111a",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX111a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BY101",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.7,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY101",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.29999999999999993,
          "end": 0.7,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY101",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.29999999999999993,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BX101b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BX101b",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY201",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.3,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BY201",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.3,
          "end": 0.7000000000000001,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY201",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.7000000000000001,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX111b",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX111b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BS01",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.7,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS01",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.29999999999999993,
          "end": 0.7,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS01",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.29999999999999993,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BX201",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 3.0
        },
        {
          "frame": "BX201",
          "direction": "Gravity",
          "value": 3.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY301",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 3.0
        },
        {
          "frame": "BY301",
          "direction": "Gravity",
          "value": 3.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX211",
          "direction": "Gravity",
          "value": 3.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX211",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 3.0
        },
        {
          "frame": "BY201",
          "direction": "Gravity",
          "value": 3.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY201",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 3.0
        },
        {
          "frame": "BX011",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.4166666666666667,
          "relative": true,
          "value_end": 2.5
        },
        {
          "frame": "BX011",
          "direction": "Gravity",
          "value": 2.5,
          "start": 0.4166666666666667,
          "end": 0.5833333333333334,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX011",
          "direction": "Gravity",
          "value": 2.5,
          "start": 0.5833333333333334,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY111",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.5
        },
        {
          "frame": "BY111",
          "direction": "Gravity",
          "value": 2.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX021",
          "direction": "Gravity",
          "value": 2.5,
          "start": 0.5833333333333333,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX021",
          "direction": "Gravity",
          "value": 2.5,
          "start": 0.41666666666666663,
          "end": 0.5833333333333333,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX021",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.41666666666666663,
          "relative": true,
          "value_end": 2.5
        },
        {
          "frame": "BY011",
          "direction": "Gravity",
          "value": 2.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY011",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.5
        },
        {
          "frame": "BX111a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BX111a",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS11",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BS11",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS11",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX121a",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX121a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BY111",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY111",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY111",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BX111b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BX111b",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY211",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BY211",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY211",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX121b",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX121b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BS11",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS11",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS11",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BX002",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 3.0
        },
        {
          "frame": "BX002",
          "direction": "Gravity",
          "value": 3.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY102",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 3.0
        },
        {
          "frame": "BY102",
          "direction": "Gravity",
          "value": 3.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX012",
          "direction": "Gravity",
          "value": 3.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX012",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 3.0
        },
        {
          "frame": "BY002",
          "direction": "Gravity",
          "value": 3.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY002",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 3.0
        },
        {
          "frame": "BX102a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BX102a",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS02",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.3,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BS02",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.3,
          "end": 0.7000000000000001,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS02",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.7000000000000001,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX112a",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX112a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BY102",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.7,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY102",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.29999999999999993,
          "end": 0.7,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY102",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.29999999999999993,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BC12",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 0.75
        },
        {
          "frame": "BC12",
          "direction": "Gravity",
          "value": 0.75,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BE2",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.10416666666666667,
          "relative": true,
          "value_end": 0.75
        },
        {
          "frame": "BE2",
          "direction": "Gravity",
          "value": 0.75,
          "start": 0.10416666666666667,
          "end": 0.8958333333333334,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BE2",
          "direction": "Gravity",
          "value": 0.75,
          "start": 0.8958333333333334,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BC22",
          "direction": "Gravity",
          "value": 0.75,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BC22",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 0.75
        },
        {
          "frame": "BX102b",
          "direction": "Gravity",
          "value": 0.75,
          "start": 0.7916666666666666,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX102b",
          "direction": "Gravity",
          "value": 0.75,
          "start": 0.0,
          "end": 0.7916666666666666,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX102a",
          "direction": "Gravity",
          "value": 0.75,
          "start": 0.20833333333333337,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX102a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.20833333333333337,
          "relative": true,
          "value_end": 0.75
        },
        {
          "frame": "BX102b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BX102b",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY202",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.3,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BY202",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.3,
          "end": 0.7000000000000001,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY202",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.7000000000000001,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX112b",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX112b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BS02",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.7,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS02",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.29999999999999993,
          "end": 0.7,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS02",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.29999999999999993,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BX202",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 3.0
        },
        {
          "frame": "BX202",
          "direction": "Gravity",
          "value": 3.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY302",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 3.0
        },
        {
          "frame": "BY302",
          "direction": "Gravity",
          "value": 3.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX212",
          "direction": "Gravity",
          "value": 3.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX212",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 3.0
        },
        {
          "frame": "BY202",
          "direction": "Gravity",
          "value": 3.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY202",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 3.0
        },
        {
          "frame": "BX012",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.4166666666666667,
          "relative": true,
          "value_end": 2.5
        },
        {
          "frame": "BX012",
          "direction": "Gravity",
          "value": 2.5,
          "start": 0.4166666666666667,
          "end": 0.5833333333333334,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX012",
          "direction": "Gravity",
          "value": 2.5,
          "start": 0.5833333333333334,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY112",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.5
        },
        {
          "frame": "BY112",
          "direction": "Gravity",
          "value": 2.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX022",
          "direction": "Gravity",
          "value": 2.5,
          "start": 0.5833333333333333,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX022",
          "direction": "Gravity",
          "value": 2.5,
          "start": 0.41666666666666663,
          "end": 0.5833333333333333,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX022",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.41666666666666663,
          "relative": true,
          "value_end": 2.5
        },
        {
          "frame": "BY012",
          "direction": "Gravity",
          "value": 2.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY012",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.5
        },
        {
          "frame": "BX112a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BX112a",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS12",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BS12",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS12",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX122a",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX122a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BY112",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY112",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY112",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BX112b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BX112b",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY212",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BY212",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY212",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX122b",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX122b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BS12",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS12",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS12",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BX003",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 3.0
        },
        {
          "frame": "BX003",
          "direction": "Gravity",
          "value": 3.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY103",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 3.0
        },
        {
          "frame": "BY103",
          "direction": "Gravity",
          "value": 3.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX013",
          "direction": "Gravity",
          "value": 3.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX013",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 3.0
        },
        {
          "frame": "BY003",
          "direction": "Gravity",
          "value": 3.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY003",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 3.0
        },
        {
          "frame": "BX103a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BX103a",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS03",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.3,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BS03",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.3,
          "end": 0.7000000000000001,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS03",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.7000000000000001,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX113a",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX113a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BY103",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.7,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY103",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.29999999999999993,
          "end": 0.7,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY103",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.29999999999999993,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BC13",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 0.75
        },
        {
          "frame": "BC13",
          "direction": "Gravity",
          "value": 0.75,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BE3",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.10416666666666667,
          "relative": true,
          "value_end": 0.75
        },
        {
          "frame": "BE3",
          "direction": "Gravity",
          "value": 0.75,
          "start": 0.10416666666666667,
          "end": 0.8958333333333334,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BE3",
          "direction": "Gravity",
          "value": 0.75,
          "start": 0.8958333333333334,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BC23",
          "direction": "Gravity",
          "value": 0.75,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BC23",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 0.75
        },
        {
          "frame": "BX103b",
          "direction": "Gravity",
          "value": 0.75,
          "start": 0.7916666666666666,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX103b",
          "direction": "Gravity",
          "value": 0.75,
          "start": 0.0,
          "end": 0.7916666666666666,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX103a",
          "direction": "Gravity",
          "value": 0.75,
          "start": 0.20833333333333337,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX103a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.20833333333333337,
          "relative": true,
          "value_end": 0.75
        },
        {
          "frame": "BX103b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BX103b",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY203",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.3,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BY203",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.3,
          "end": 0.7000000000000001,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY203",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.7000000000000001,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX113b",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX113b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BS03",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.7,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS03",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.29999999999999993,
          "end": 0.7,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS03",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.29999999999999993,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BX203",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 3.0
        },
        {
          "frame": "BX203",
          "direction": "Gravity",
          "value": 3.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY303",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 3.0
        },
        {
          "frame": "BY303",
          "direction": "Gravity",
          "value": 3.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX213",
          "direction": "Gravity",
          "value": 3.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX213",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 3.0
        },
        {
          "frame": "BY203",
          "direction": "Gravity",
          "value": 3.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY203",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 3.0
        },
        {
          "frame": "BX013",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.4166666666666667,
          "relative": true,
          "value_end": 2.5
        },
        {
          "frame": "BX013",
          "direction": "Gravity",
          "value": 2.5,
          "start": 0.4166666666666667,
          "end": 0.5833333333333334,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX013",
          "direction": "Gravity",
          "value": 2.5,
          "start": 0.5833333333333334,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY113",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.5
        },
        {
          "frame": "BY113",
          "direction": "Gravity",
          "value": 2.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX023",
          "direction": "Gravity",
          "value": 2.5,
          "start": 0.5833333333333333,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX023",
          "direction": "Gravity",
          "value": 2.5,
          "start": 0.41666666666666663,
          "end": 0.5833333333333333,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX023",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.41666666666666663,
          "relative": true,
          "value_end": 2.5
        },
        {
          "frame": "BY013",
          "direction": "Gravity",
          "value": 2.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY013",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.5
        },
        {
          "frame": "BX113a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BX113a",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS13",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BS13",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS13",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX123a",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX123a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BY113",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY113",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY113",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BX113b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BX113b",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY213",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BY213",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY213",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX123b",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX123b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BS13",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS13",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS13",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BX004",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 3.0
        },
        {
          "frame": "BX004",
          "direction": "Gravity",
          "value": 3.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY104",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 3.0
        },
        {
          "frame": "BY104",
          "direction": "Gravity",
          "value": 3.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX014",
          "direction": "Gravity",
          "value": 3.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX014",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 3.0
        },
        {
          "frame": "BY004",
          "direction": "Gravity",
          "value": 3.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY004",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 3.0
        },
        {
          "frame": "BX104a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BX104a",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS04",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.3,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BS04",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.3,
          "end": 0.7000000000000001,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS04",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.7000000000000001,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX114a",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX114a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BY104",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.7,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY104",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.29999999999999993,
          "end": 0.7,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY104",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.29999999999999993,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BC14",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 0.75
        },
        {
          "frame": "BC14",
          "direction": "Gravity",
          "value": 0.75,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BE4",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.10416666666666667,
          "relative": true,
          "value_end": 0.75
        },
        {
          "frame": "BE4",
          "direction": "Gravity",
          "value": 0.75,
          "start": 0.10416666666666667,
          "end": 0.8958333333333334,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BE4",
          "direction": "Gravity",
          "value": 0.75,
          "start": 0.8958333333333334,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BC24",
          "direction": "Gravity",
          "value": 0.75,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BC24",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 0.75
        },
        {
          "frame": "BX104b",
          "direction": "Gravity",
          "value": 0.75,
          "start": 0.7916666666666666,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX104b",
          "direction": "Gravity",
          "value": 0.75,
          "start": 0.0,
          "end": 0.7916666666666666,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX104a",
          "direction": "Gravity",
          "value": 0.75,
          "start": 0.20833333333333337,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX104a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.20833333333333337,
          "relative": true,
          "value_end": 0.75
        },
        {
          "frame": "BX104b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BX104b",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY204",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.3,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BY204",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.3,
          "end": 0.7000000000000001,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY204",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.7000000000000001,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX114b",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX114b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BS04",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.7,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS04",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.29999999999999993,
          "end": 0.7,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS04",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.29999999999999993,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BX014",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.4166666666666667,
          "relative": true,
          "value_end": 2.5
        },
        {
          "frame": "BX014",
          "direction": "Gravity",
          "value": 2.5,
          "start": 0.4166666666666667,
          "end": 0.5833333333333334,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX014",
          "direction": "Gravity",
          "value": 2.5,
          "start": 0.5833333333333334,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY114",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.5
        },
        {
          "frame": "BY114",
          "direction": "Gravity",
          "value": 2.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX024",
          "direction": "Gravity",
          "value": 2.5,
          "start": 0.5833333333333333,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX024",
          "direction": "Gravity",
          "value": 2.5,
          "start": 0.41666666666666663,
          "end": 0.5833333333333333,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX024",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.41666666666666663,
          "relative": true,
          "value_end": 2.5
        },
        {
          "frame": "BY014",
          "direction": "Gravity",
          "value": 2.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY014",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.5
        },
        {
          "frame": "BX114a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BX114a",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS14",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BS14",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS14",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX124a",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX124a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BY114",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY114",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY114",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BX114b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BX114b",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY214",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BY214",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY214",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX124b",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX124b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.7999999999999998
        },
        {
          "frame": "BS14",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS14",
          "direction": "Gravity",
          "value": 1.7999999999999998,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS14",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 1.7999999999999998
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
      "action": {
        "type": "long_term",
        "gamma_f": 1.2,
        "gamma_fav": 0.9,
        "group": null,
        "reduced": null
      },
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
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BX001",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY101",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BY101",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX011",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX011",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BY001",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY001",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BX101a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX101a",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS01",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.3,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BS01",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.3,
          "end": 0.7000000000000001,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS01",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.7000000000000001,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX111a",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX111a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BY101",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.7,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY101",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.29999999999999993,
          "end": 0.7,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY101",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.29999999999999993,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX101b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX101b",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY201",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.3,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BY201",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.3,
          "end": 0.7000000000000001,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY201",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.7000000000000001,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX111b",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX111b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BS01",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.7,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS01",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.29999999999999993,
          "end": 0.7,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS01",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.29999999999999993,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX201",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BX201",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY301",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BY301",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX211",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX211",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BY201",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY201",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BX011",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.4166666666666667,
          "relative": true,
          "value_end": 7.5
        },
        {
          "frame": "BX011",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.4166666666666667,
          "end": 0.5833333333333334,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX011",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.5833333333333334,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY111",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 7.5
        },
        {
          "frame": "BY111",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX021",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.5833333333333333,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX021",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.41666666666666663,
          "end": 0.5833333333333333,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX021",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.41666666666666663,
          "relative": true,
          "value_end": 7.5
        },
        {
          "frame": "BY011",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY011",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 7.5
        },
        {
          "frame": "BX111a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX111a",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS11",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BS11",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS11",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX121a",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX121a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BY111",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY111",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY111",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX111b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX111b",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY211",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BY211",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY211",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX121b",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX121b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BS11",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS11",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS11",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX002",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BX002",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY102",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BY102",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX012",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX012",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BY002",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY002",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BX102a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX102a",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS02",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.3,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BS02",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.3,
          "end": 0.7000000000000001,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS02",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.7000000000000001,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX112a",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX112a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BY102",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.7,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY102",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.29999999999999993,
          "end": 0.7,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY102",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.29999999999999993,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BC12",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.25
        },
        {
          "frame": "BC12",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BE2",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.10416666666666667,
          "relative": true,
          "value_end": 2.25
        },
        {
          "frame": "BE2",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.10416666666666667,
          "end": 0.8958333333333334,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BE2",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.8958333333333334,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BC22",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BC22",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.25
        },
        {
          "frame": "BX102b",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.7916666666666666,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX102b",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.0,
          "end": 0.7916666666666666,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX102a",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.20833333333333337,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX102a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.20833333333333337,
          "relative": true,
          "value_end": 2.25
        },
        {
          "frame": "BX102b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX102b",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY202",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.3,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BY202",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.3,
          "end": 0.7000000000000001,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY202",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.7000000000000001,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX112b",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX112b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BS02",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.7,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS02",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.29999999999999993,
          "end": 0.7,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS02",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.29999999999999993,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX202",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BX202",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY302",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BY302",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX212",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX212",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BY202",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY202",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BX012",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.4166666666666667,
          "relative": true,
          "value_end": 7.5
        },
        {
          "frame": "BX012",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.4166666666666667,
          "end": 0.5833333333333334,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX012",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.5833333333333334,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY112",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 7.5
        },
        {
          "frame": "BY112",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX022",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.5833333333333333,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX022",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.41666666666666663,
          "end": 0.5833333333333333,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX022",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.41666666666666663,
          "relative": true,
          "value_end": 7.5
        },
        {
          "frame": "BY012",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY012",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 7.5
        },
        {
          "frame": "BX112a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX112a",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS12",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BS12",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS12",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX122a",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX122a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BY112",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY112",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY112",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX112b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX112b",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY212",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BY212",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY212",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX122b",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX122b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BS12",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS12",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS12",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX003",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BX003",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY103",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BY103",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX013",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX013",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BY003",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY003",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BX103a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX103a",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS03",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.3,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BS03",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.3,
          "end": 0.7000000000000001,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS03",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.7000000000000001,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX113a",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX113a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BY103",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.7,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY103",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.29999999999999993,
          "end": 0.7,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY103",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.29999999999999993,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BC13",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.25
        },
        {
          "frame": "BC13",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BE3",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.10416666666666667,
          "relative": true,
          "value_end": 2.25
        },
        {
          "frame": "BE3",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.10416666666666667,
          "end": 0.8958333333333334,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BE3",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.8958333333333334,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BC23",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BC23",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.25
        },
        {
          "frame": "BX103b",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.7916666666666666,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX103b",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.0,
          "end": 0.7916666666666666,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX103a",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.20833333333333337,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX103a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.20833333333333337,
          "relative": true,
          "value_end": 2.25
        },
        {
          "frame": "BX103b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX103b",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY203",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.3,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BY203",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.3,
          "end": 0.7000000000000001,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY203",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.7000000000000001,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX113b",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX113b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BS03",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.7,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS03",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.29999999999999993,
          "end": 0.7,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS03",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.29999999999999993,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX203",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BX203",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY303",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BY303",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX213",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX213",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BY203",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY203",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BX013",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.4166666666666667,
          "relative": true,
          "value_end": 7.5
        },
        {
          "frame": "BX013",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.4166666666666667,
          "end": 0.5833333333333334,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX013",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.5833333333333334,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY113",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 7.5
        },
        {
          "frame": "BY113",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX023",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.5833333333333333,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX023",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.41666666666666663,
          "end": 0.5833333333333333,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX023",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.41666666666666663,
          "relative": true,
          "value_end": 7.5
        },
        {
          "frame": "BY013",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY013",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 7.5
        },
        {
          "frame": "BX113a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX113a",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS13",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BS13",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS13",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX123a",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX123a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BY113",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY113",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY113",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX113b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX113b",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY213",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BY213",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY213",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX123b",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX123b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BS13",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS13",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS13",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX004",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BX004",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY104",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BY104",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX014",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX014",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BY004",
          "direction": "Gravity",
          "value": 9.0,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY004",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 9.0
        },
        {
          "frame": "BX104a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX104a",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS04",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.3,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BS04",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.3,
          "end": 0.7000000000000001,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS04",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.7000000000000001,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX114a",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX114a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BY104",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.7,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY104",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.29999999999999993,
          "end": 0.7,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY104",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.29999999999999993,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BC14",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.25
        },
        {
          "frame": "BC14",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BE4",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.10416666666666667,
          "relative": true,
          "value_end": 2.25
        },
        {
          "frame": "BE4",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.10416666666666667,
          "end": 0.8958333333333334,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BE4",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.8958333333333334,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BC24",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BC24",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.25
        },
        {
          "frame": "BX104b",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.7916666666666666,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX104b",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.0,
          "end": 0.7916666666666666,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX104a",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.20833333333333337,
          "end": 1.0,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX104a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.20833333333333337,
          "relative": true,
          "value_end": 2.25
        },
        {
          "frame": "BX104b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX104b",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY204",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.3,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BY204",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.3,
          "end": 0.7000000000000001,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY204",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.7000000000000001,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX114b",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX114b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BS04",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.7,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS04",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.29999999999999993,
          "end": 0.7,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS04",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.29999999999999993,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX014",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.4166666666666667,
          "relative": true,
          "value_end": 7.5
        },
        {
          "frame": "BX014",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.4166666666666667,
          "end": 0.5833333333333334,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX014",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.5833333333333334,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY114",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 7.5
        },
        {
          "frame": "BY114",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX024",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.5833333333333333,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX024",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.41666666666666663,
          "end": 0.5833333333333333,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX024",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.41666666666666663,
          "relative": true,
          "value_end": 7.5
        },
        {
          "frame": "BY014",
          "direction": "Gravity",
          "value": 7.5,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY014",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 7.5
        },
        {
          "frame": "BX114a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX114a",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS14",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BS14",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS14",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX124a",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX124a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BY114",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY114",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY114",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX114b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BX114b",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY214",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BY214",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY214",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX124b",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX124b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 5.3999999999999995
        },
        {
          "frame": "BS14",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS14",
          "direction": "Gravity",
          "value": 5.3999999999999995,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS14",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 5.3999999999999995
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
      "action": {
        "type": "short_term",
        "gamma_f": 1.3,
        "gamma_fav": 0.9,
        "group": null,
        "reduced": 0.35
      },
      "action_en1990": null,
      "action_asce7": null
    },
    {
      "name": "ROOF",
      "self_weight": 0.0,
      "nodal": [],
      "distributed": [
        {
          "frame": "BX204",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.25
        },
        {
          "frame": "BX204",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY304",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.25
        },
        {
          "frame": "BY304",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX214",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX214",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.25
        },
        {
          "frame": "BY204",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY204",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.25
        },
        {
          "frame": "BX005",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.25
        },
        {
          "frame": "BX005",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY105",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.25
        },
        {
          "frame": "BY105",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX015",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX015",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.25
        },
        {
          "frame": "BY005",
          "direction": "Gravity",
          "value": 2.25,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY005",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 2.25
        },
        {
          "frame": "BX105a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.3499999999999999
        },
        {
          "frame": "BX105a",
          "direction": "Gravity",
          "value": 1.3499999999999999,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS05",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.3,
          "relative": true,
          "value_end": 1.3499999999999999
        },
        {
          "frame": "BS05",
          "direction": "Gravity",
          "value": 1.3499999999999999,
          "start": 0.3,
          "end": 0.7000000000000001,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS05",
          "direction": "Gravity",
          "value": 1.3499999999999999,
          "start": 0.7000000000000001,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX115a",
          "direction": "Gravity",
          "value": 1.3499999999999999,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX115a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.3499999999999999
        },
        {
          "frame": "BY105",
          "direction": "Gravity",
          "value": 1.3499999999999999,
          "start": 0.7,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY105",
          "direction": "Gravity",
          "value": 1.3499999999999999,
          "start": 0.29999999999999993,
          "end": 0.7,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY105",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.29999999999999993,
          "relative": true,
          "value_end": 1.3499999999999999
        },
        {
          "frame": "BX105b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.3499999999999999
        },
        {
          "frame": "BX105b",
          "direction": "Gravity",
          "value": 1.3499999999999999,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY205",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.3,
          "relative": true,
          "value_end": 1.3499999999999999
        },
        {
          "frame": "BY205",
          "direction": "Gravity",
          "value": 1.3499999999999999,
          "start": 0.3,
          "end": 0.7000000000000001,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY205",
          "direction": "Gravity",
          "value": 1.3499999999999999,
          "start": 0.7000000000000001,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX115b",
          "direction": "Gravity",
          "value": 1.3499999999999999,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX115b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.3499999999999999
        },
        {
          "frame": "BS05",
          "direction": "Gravity",
          "value": 1.3499999999999999,
          "start": 0.7,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS05",
          "direction": "Gravity",
          "value": 1.3499999999999999,
          "start": 0.29999999999999993,
          "end": 0.7,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS05",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.29999999999999993,
          "relative": true,
          "value_end": 1.3499999999999999
        },
        {
          "frame": "BX015",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.4166666666666667,
          "relative": true,
          "value_end": 1.875
        },
        {
          "frame": "BX015",
          "direction": "Gravity",
          "value": 1.875,
          "start": 0.4166666666666667,
          "end": 0.5833333333333334,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX015",
          "direction": "Gravity",
          "value": 1.875,
          "start": 0.5833333333333334,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY115",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.875
        },
        {
          "frame": "BY115",
          "direction": "Gravity",
          "value": 1.875,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX025",
          "direction": "Gravity",
          "value": 1.875,
          "start": 0.5833333333333333,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX025",
          "direction": "Gravity",
          "value": 1.875,
          "start": 0.41666666666666663,
          "end": 0.5833333333333333,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BX025",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.41666666666666663,
          "relative": true,
          "value_end": 1.875
        },
        {
          "frame": "BY015",
          "direction": "Gravity",
          "value": 1.875,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY015",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.875
        },
        {
          "frame": "BX115a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.3499999999999999
        },
        {
          "frame": "BX115a",
          "direction": "Gravity",
          "value": 1.3499999999999999,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS15",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 1.3499999999999999
        },
        {
          "frame": "BS15",
          "direction": "Gravity",
          "value": 1.3499999999999999,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS15",
          "direction": "Gravity",
          "value": 1.3499999999999999,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX125a",
          "direction": "Gravity",
          "value": 1.3499999999999999,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX125a",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.3499999999999999
        },
        {
          "frame": "BY115",
          "direction": "Gravity",
          "value": 1.3499999999999999,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY115",
          "direction": "Gravity",
          "value": 1.3499999999999999,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY115",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 1.3499999999999999
        },
        {
          "frame": "BX115b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.3499999999999999
        },
        {
          "frame": "BX115b",
          "direction": "Gravity",
          "value": 1.3499999999999999,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BY215",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 1.3499999999999999
        },
        {
          "frame": "BY215",
          "direction": "Gravity",
          "value": 1.3499999999999999,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BY215",
          "direction": "Gravity",
          "value": 1.3499999999999999,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX125b",
          "direction": "Gravity",
          "value": 1.3499999999999999,
          "start": 0.5,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BX125b",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.5,
          "relative": true,
          "value_end": 1.3499999999999999
        },
        {
          "frame": "BS15",
          "direction": "Gravity",
          "value": 1.3499999999999999,
          "start": 0.64,
          "end": 1.0,
          "relative": true,
          "value_end": 0.0
        },
        {
          "frame": "BS15",
          "direction": "Gravity",
          "value": 1.3499999999999999,
          "start": 0.36,
          "end": 0.64,
          "relative": true,
          "value_end": null
        },
        {
          "frame": "BS15",
          "direction": "Gravity",
          "value": 0.0,
          "start": 0.0,
          "end": 0.36,
          "relative": true,
          "value_end": 1.3499999999999999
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
      "action": {
        "type": "short_term",
        "gamma_f": 1.3,
        "gamma_fav": 0.9,
        "group": null,
        "reduced": null
      },
      "action_en1990": null,
      "action_asce7": null
    },
    {
      "name": "WX+",
      "self_weight": 0.0,
      "nodal": [
        {
          "node": "N001",
          "values": [
            6.352500000000001,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N301",
          "values": [
            6.352500000000001,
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
            11.64625,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N311",
          "values": [
            11.64625,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N021",
          "values": [
            5.29375,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N321",
          "values": [
            5.29375,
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
            5.7749999999999995,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N302",
          "values": [
            5.7749999999999995,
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
            10.587499999999999,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N312",
          "values": [
            10.587499999999999,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N022",
          "values": [
            4.8125,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N322",
          "values": [
            4.8125,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N003",
          "values": [
            5.7749999999999995,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N303",
          "values": [
            5.7749999999999995,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N013",
          "values": [
            10.587499999999999,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N313",
          "values": [
            10.587499999999999,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N023",
          "values": [
            4.8125,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N323",
          "values": [
            4.8125,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N004",
          "values": [
            5.775,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N304",
          "values": [
            5.775,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N014",
          "values": [
            10.587500000000002,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N314",
          "values": [
            10.587500000000002,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N024",
          "values": [
            4.812500000000001,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N324",
          "values": [
            4.812500000000001,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N005",
          "values": [
            2.8875,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N205",
          "values": [
            2.8875,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N015",
          "values": [
            5.293750000000001,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N215",
          "values": [
            5.293750000000001,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N025",
          "values": [
            2.4062500000000004,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N225",
          "values": [
            2.4062500000000004,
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
      "action": {
        "type": "short_term",
        "gamma_f": 2.1,
        "gamma_fav": 0.9,
        "group": "WIND",
        "reduced": null
      },
      "action_en1990": null,
      "action_asce7": null
    },
    {
      "name": "WX-",
      "self_weight": 0.0,
      "nodal": [
        {
          "node": "N001",
          "values": [
            -6.352500000000001,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N301",
          "values": [
            -6.352500000000001,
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
            -11.64625,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N311",
          "values": [
            -11.64625,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N021",
          "values": [
            -5.29375,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N321",
          "values": [
            -5.29375,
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
            -5.7749999999999995,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N302",
          "values": [
            -5.7749999999999995,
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
            -10.587499999999999,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N312",
          "values": [
            -10.587499999999999,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N022",
          "values": [
            -4.8125,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N322",
          "values": [
            -4.8125,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N003",
          "values": [
            -5.7749999999999995,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N303",
          "values": [
            -5.7749999999999995,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N013",
          "values": [
            -10.587499999999999,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N313",
          "values": [
            -10.587499999999999,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N023",
          "values": [
            -4.8125,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N323",
          "values": [
            -4.8125,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N004",
          "values": [
            -5.775,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N304",
          "values": [
            -5.775,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N014",
          "values": [
            -10.587500000000002,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N314",
          "values": [
            -10.587500000000002,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N024",
          "values": [
            -4.812500000000001,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N324",
          "values": [
            -4.812500000000001,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N005",
          "values": [
            -2.8875,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N205",
          "values": [
            -2.8875,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N015",
          "values": [
            -5.293750000000001,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N215",
          "values": [
            -5.293750000000001,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N025",
          "values": [
            -2.4062500000000004,
            0.0,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N225",
          "values": [
            -2.4062500000000004,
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
      "action": {
        "type": "short_term",
        "gamma_f": 2.1,
        "gamma_fav": 0.9,
        "group": "WIND",
        "reduced": null
      },
      "action_en1990": null,
      "action_asce7": null
    },
    {
      "name": "WY+",
      "self_weight": 0.0,
      "nodal": [
        {
          "node": "N001",
          "values": [
            0.0,
            6.352500000000001,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N021",
          "values": [
            0.0,
            6.352500000000001,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N101",
          "values": [
            0.0,
            13.9755,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N121",
          "values": [
            0.0,
            13.9755,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N201",
          "values": [
            0.0,
            13.9755,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N221",
          "values": [
            0.0,
            13.9755,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N301",
          "values": [
            0.0,
            6.352500000000001,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N321",
          "values": [
            0.0,
            6.352500000000001,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N002",
          "values": [
            0.0,
            5.7749999999999995,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N022",
          "values": [
            0.0,
            5.7749999999999995,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N102",
          "values": [
            0.0,
            12.704999999999998,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N122",
          "values": [
            0.0,
            12.704999999999998,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N202",
          "values": [
            0.0,
            12.704999999999998,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N222",
          "values": [
            0.0,
            12.704999999999998,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N302",
          "values": [
            0.0,
            5.7749999999999995,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N322",
          "values": [
            0.0,
            5.7749999999999995,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N003",
          "values": [
            0.0,
            5.7749999999999995,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N023",
          "values": [
            0.0,
            5.7749999999999995,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N103",
          "values": [
            0.0,
            12.704999999999998,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N123",
          "values": [
            0.0,
            12.704999999999998,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N203",
          "values": [
            0.0,
            12.704999999999998,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N223",
          "values": [
            0.0,
            12.704999999999998,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N303",
          "values": [
            0.0,
            5.7749999999999995,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N323",
          "values": [
            0.0,
            5.7749999999999995,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N004",
          "values": [
            0.0,
            5.775,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N024",
          "values": [
            0.0,
            5.775,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N104",
          "values": [
            0.0,
            12.705000000000002,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N124",
          "values": [
            0.0,
            12.705000000000002,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N204",
          "values": [
            0.0,
            12.705000000000002,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N224",
          "values": [
            0.0,
            12.705000000000002,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N304",
          "values": [
            0.0,
            5.775,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N324",
          "values": [
            0.0,
            5.775,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N005",
          "values": [
            0.0,
            2.8875,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N025",
          "values": [
            0.0,
            2.8875,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N105",
          "values": [
            0.0,
            6.352500000000001,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N125",
          "values": [
            0.0,
            6.352500000000001,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N205",
          "values": [
            0.0,
            3.4650000000000003,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N225",
          "values": [
            0.0,
            3.4650000000000003,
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
      "action": {
        "type": "short_term",
        "gamma_f": 2.1,
        "gamma_fav": 0.9,
        "group": "WIND",
        "reduced": null
      },
      "action_en1990": null,
      "action_asce7": null
    },
    {
      "name": "WY-",
      "self_weight": 0.0,
      "nodal": [
        {
          "node": "N001",
          "values": [
            0.0,
            -6.352500000000001,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N021",
          "values": [
            0.0,
            -6.352500000000001,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N101",
          "values": [
            0.0,
            -13.9755,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N121",
          "values": [
            0.0,
            -13.9755,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N201",
          "values": [
            0.0,
            -13.9755,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N221",
          "values": [
            0.0,
            -13.9755,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N301",
          "values": [
            0.0,
            -6.352500000000001,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N321",
          "values": [
            0.0,
            -6.352500000000001,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N002",
          "values": [
            0.0,
            -5.7749999999999995,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N022",
          "values": [
            0.0,
            -5.7749999999999995,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N102",
          "values": [
            0.0,
            -12.704999999999998,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N122",
          "values": [
            0.0,
            -12.704999999999998,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N202",
          "values": [
            0.0,
            -12.704999999999998,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N222",
          "values": [
            0.0,
            -12.704999999999998,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N302",
          "values": [
            0.0,
            -5.7749999999999995,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N322",
          "values": [
            0.0,
            -5.7749999999999995,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N003",
          "values": [
            0.0,
            -5.7749999999999995,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N023",
          "values": [
            0.0,
            -5.7749999999999995,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N103",
          "values": [
            0.0,
            -12.704999999999998,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N123",
          "values": [
            0.0,
            -12.704999999999998,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N203",
          "values": [
            0.0,
            -12.704999999999998,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N223",
          "values": [
            0.0,
            -12.704999999999998,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N303",
          "values": [
            0.0,
            -5.7749999999999995,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N323",
          "values": [
            0.0,
            -5.7749999999999995,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N004",
          "values": [
            0.0,
            -5.775,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N024",
          "values": [
            0.0,
            -5.775,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N104",
          "values": [
            0.0,
            -12.705000000000002,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N124",
          "values": [
            0.0,
            -12.705000000000002,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N204",
          "values": [
            0.0,
            -12.705000000000002,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N224",
          "values": [
            0.0,
            -12.705000000000002,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N304",
          "values": [
            0.0,
            -5.775,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N324",
          "values": [
            0.0,
            -5.775,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N005",
          "values": [
            0.0,
            -2.8875,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N025",
          "values": [
            0.0,
            -2.8875,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N105",
          "values": [
            0.0,
            -6.352500000000001,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N125",
          "values": [
            0.0,
            -6.352500000000001,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N205",
          "values": [
            0.0,
            -3.4650000000000003,
            0.0,
            0.0,
            0.0,
            0.0
          ]
        },
        {
          "node": "N225",
          "values": [
            0.0,
            -3.4650000000000003,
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
      "action": {
        "type": "short_term",
        "gamma_f": 2.1,
        "gamma_fav": 0.9,
        "group": "WIND",
        "reduced": null
      },
      "action_en1990": null,
      "action_asce7": null
    }
  ],
  "combinations": [
    {
      "name": "TCVN-B1",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B2",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "LIVE": 1.3
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B3",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "ROOF": 1.3
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B4",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "WX+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B5",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "WX-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B6",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "WY+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B7",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "WY-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B8",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "LIVE": 1.3,
        "ROOF": 1.1700000000000002
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B9",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "LIVE": 1.1700000000000002,
        "ROOF": 1.3
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B10",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "LIVE": 1.3,
        "WX+": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B11",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "LIVE": 1.3,
        "WX-": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B12",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "LIVE": 1.3,
        "WY+": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B13",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "LIVE": 1.3,
        "WY-": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B14",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "LIVE": 1.1700000000000002,
        "WX+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B15",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "LIVE": 1.1700000000000002,
        "WX-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B16",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "LIVE": 1.1700000000000002,
        "WY+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B17",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "LIVE": 1.1700000000000002,
        "WY-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B18",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "ROOF": 1.3,
        "WX+": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B19",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "ROOF": 1.3,
        "WX-": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B20",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "ROOF": 1.3,
        "WY+": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B21",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "ROOF": 1.3,
        "WY-": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B22",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "ROOF": 1.1700000000000002,
        "WX+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B23",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "ROOF": 1.1700000000000002,
        "WX-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B24",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "ROOF": 1.1700000000000002,
        "WY+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B25",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "ROOF": 1.1700000000000002,
        "WY-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B26",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "LIVE": 1.3,
        "ROOF": 1.1700000000000002,
        "WX+": 1.47
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B27",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "LIVE": 1.3,
        "ROOF": 1.1700000000000002,
        "WX-": 1.47
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B28",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "LIVE": 1.3,
        "ROOF": 1.1700000000000002,
        "WY+": 1.47
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B29",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "LIVE": 1.3,
        "ROOF": 1.1700000000000002,
        "WY-": 1.47
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B30",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "LIVE": 1.3,
        "ROOF": 0.9099999999999999,
        "WX+": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B31",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "LIVE": 1.3,
        "ROOF": 0.9099999999999999,
        "WX-": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B32",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "LIVE": 1.3,
        "ROOF": 0.9099999999999999,
        "WY+": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B33",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "LIVE": 1.3,
        "ROOF": 0.9099999999999999,
        "WY-": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B34",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "LIVE": 1.1700000000000002,
        "ROOF": 1.3,
        "WX+": 1.47
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B35",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "LIVE": 1.1700000000000002,
        "ROOF": 1.3,
        "WX-": 1.47
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B36",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "LIVE": 1.1700000000000002,
        "ROOF": 1.3,
        "WY+": 1.47
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B37",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "LIVE": 1.1700000000000002,
        "ROOF": 1.3,
        "WY-": 1.47
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B38",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "LIVE": 0.9099999999999999,
        "ROOF": 1.3,
        "WX+": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B39",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "LIVE": 0.9099999999999999,
        "ROOF": 1.3,
        "WX-": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B40",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "LIVE": 0.9099999999999999,
        "ROOF": 1.3,
        "WY+": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B41",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "LIVE": 0.9099999999999999,
        "ROOF": 1.3,
        "WY-": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B42",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "LIVE": 1.1700000000000002,
        "ROOF": 0.9099999999999999,
        "WX+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B43",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "LIVE": 1.1700000000000002,
        "ROOF": 0.9099999999999999,
        "WX-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B44",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "LIVE": 1.1700000000000002,
        "ROOF": 0.9099999999999999,
        "WY+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B45",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "LIVE": 1.1700000000000002,
        "ROOF": 0.9099999999999999,
        "WY-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B46",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "LIVE": 0.9099999999999999,
        "ROOF": 1.1700000000000002,
        "WX+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B47",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "LIVE": 0.9099999999999999,
        "ROOF": 1.1700000000000002,
        "WX-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B48",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "LIVE": 0.9099999999999999,
        "ROOF": 1.1700000000000002,
        "WY+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B49",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "LIVE": 0.9099999999999999,
        "ROOF": 1.1700000000000002,
        "WY-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B50",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B51",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "LIVE": 1.3
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B52",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "ROOF": 1.3
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B53",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "WX+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B54",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "WX-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B55",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "WY+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B56",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "WY-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B57",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "LIVE": 1.3,
        "ROOF": 1.1700000000000002
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B58",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "LIVE": 1.1700000000000002,
        "ROOF": 1.3
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B59",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "LIVE": 1.3,
        "WX+": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B60",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "LIVE": 1.3,
        "WX-": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B61",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "LIVE": 1.3,
        "WY+": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B62",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "LIVE": 1.3,
        "WY-": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B63",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "LIVE": 1.1700000000000002,
        "WX+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B64",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "LIVE": 1.1700000000000002,
        "WX-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B65",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "LIVE": 1.1700000000000002,
        "WY+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B66",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "LIVE": 1.1700000000000002,
        "WY-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B67",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "ROOF": 1.3,
        "WX+": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B68",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "ROOF": 1.3,
        "WX-": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B69",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "ROOF": 1.3,
        "WY+": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B70",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "ROOF": 1.3,
        "WY-": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B71",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "ROOF": 1.1700000000000002,
        "WX+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B72",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "ROOF": 1.1700000000000002,
        "WX-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B73",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "ROOF": 1.1700000000000002,
        "WY+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B74",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "ROOF": 1.1700000000000002,
        "WY-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B75",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "LIVE": 1.3,
        "ROOF": 1.1700000000000002,
        "WX+": 1.47
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B76",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "LIVE": 1.3,
        "ROOF": 1.1700000000000002,
        "WX-": 1.47
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B77",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "LIVE": 1.3,
        "ROOF": 1.1700000000000002,
        "WY+": 1.47
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B78",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "LIVE": 1.3,
        "ROOF": 1.1700000000000002,
        "WY-": 1.47
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B79",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "LIVE": 1.3,
        "ROOF": 0.9099999999999999,
        "WX+": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B80",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "LIVE": 1.3,
        "ROOF": 0.9099999999999999,
        "WX-": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B81",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "LIVE": 1.3,
        "ROOF": 0.9099999999999999,
        "WY+": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B82",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "LIVE": 1.3,
        "ROOF": 0.9099999999999999,
        "WY-": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B83",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "LIVE": 1.1700000000000002,
        "ROOF": 1.3,
        "WX+": 1.47
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B84",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "LIVE": 1.1700000000000002,
        "ROOF": 1.3,
        "WX-": 1.47
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B85",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "LIVE": 1.1700000000000002,
        "ROOF": 1.3,
        "WY+": 1.47
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B86",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "LIVE": 1.1700000000000002,
        "ROOF": 1.3,
        "WY-": 1.47
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B87",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "LIVE": 0.9099999999999999,
        "ROOF": 1.3,
        "WX+": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B88",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "LIVE": 0.9099999999999999,
        "ROOF": 1.3,
        "WX-": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B89",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "LIVE": 0.9099999999999999,
        "ROOF": 1.3,
        "WY+": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B90",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "LIVE": 0.9099999999999999,
        "ROOF": 1.3,
        "WY-": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B91",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "LIVE": 1.1700000000000002,
        "ROOF": 0.9099999999999999,
        "WX+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B92",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "LIVE": 1.1700000000000002,
        "ROOF": 0.9099999999999999,
        "WX-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B93",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "LIVE": 1.1700000000000002,
        "ROOF": 0.9099999999999999,
        "WY+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B94",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "LIVE": 1.1700000000000002,
        "ROOF": 0.9099999999999999,
        "WY-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B95",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "LIVE": 0.9099999999999999,
        "ROOF": 1.1700000000000002,
        "WX+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B96",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "LIVE": 0.9099999999999999,
        "ROOF": 1.1700000000000002,
        "WX-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B97",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "LIVE": 0.9099999999999999,
        "ROOF": 1.1700000000000002,
        "WY+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B98",
      "factors": {
        "DEAD": 1.1,
        "FINISH": 1.3,
        "WALL": 1.1,
        "PARTITION": 1.2,
        "LIVE": 0.9099999999999999,
        "ROOF": 1.1700000000000002,
        "WY-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B99",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B100",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "LIVE": 1.3
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B101",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "ROOF": 1.3
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B102",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "WX+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B103",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "WX-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B104",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "WY+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B105",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "WY-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B106",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "LIVE": 1.3,
        "ROOF": 1.1700000000000002
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B107",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "LIVE": 1.1700000000000002,
        "ROOF": 1.3
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B108",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "LIVE": 1.3,
        "WX+": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B109",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "LIVE": 1.3,
        "WX-": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B110",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "LIVE": 1.3,
        "WY+": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B111",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "LIVE": 1.3,
        "WY-": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B112",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "LIVE": 1.1700000000000002,
        "WX+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B113",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "LIVE": 1.1700000000000002,
        "WX-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B114",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "LIVE": 1.1700000000000002,
        "WY+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B115",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "LIVE": 1.1700000000000002,
        "WY-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B116",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "ROOF": 1.3,
        "WX+": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B117",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "ROOF": 1.3,
        "WX-": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B118",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "ROOF": 1.3,
        "WY+": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B119",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "ROOF": 1.3,
        "WY-": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B120",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "ROOF": 1.1700000000000002,
        "WX+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B121",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "ROOF": 1.1700000000000002,
        "WX-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B122",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "ROOF": 1.1700000000000002,
        "WY+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B123",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "ROOF": 1.1700000000000002,
        "WY-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B124",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "LIVE": 1.3,
        "ROOF": 1.1700000000000002,
        "WX+": 1.47
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B125",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "LIVE": 1.3,
        "ROOF": 1.1700000000000002,
        "WX-": 1.47
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B126",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "LIVE": 1.3,
        "ROOF": 1.1700000000000002,
        "WY+": 1.47
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B127",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "LIVE": 1.3,
        "ROOF": 1.1700000000000002,
        "WY-": 1.47
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B128",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "LIVE": 1.3,
        "ROOF": 0.9099999999999999,
        "WX+": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B129",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "LIVE": 1.3,
        "ROOF": 0.9099999999999999,
        "WX-": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B130",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "LIVE": 1.3,
        "ROOF": 0.9099999999999999,
        "WY+": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B131",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "LIVE": 1.3,
        "ROOF": 0.9099999999999999,
        "WY-": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B132",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "LIVE": 1.1700000000000002,
        "ROOF": 1.3,
        "WX+": 1.47
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B133",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "LIVE": 1.1700000000000002,
        "ROOF": 1.3,
        "WX-": 1.47
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B134",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "LIVE": 1.1700000000000002,
        "ROOF": 1.3,
        "WY+": 1.47
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B135",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "LIVE": 1.1700000000000002,
        "ROOF": 1.3,
        "WY-": 1.47
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B136",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "LIVE": 0.9099999999999999,
        "ROOF": 1.3,
        "WX+": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B137",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "LIVE": 0.9099999999999999,
        "ROOF": 1.3,
        "WX-": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B138",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "LIVE": 0.9099999999999999,
        "ROOF": 1.3,
        "WY+": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B139",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "LIVE": 0.9099999999999999,
        "ROOF": 1.3,
        "WY-": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B140",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "LIVE": 1.1700000000000002,
        "ROOF": 0.9099999999999999,
        "WX+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B141",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "LIVE": 1.1700000000000002,
        "ROOF": 0.9099999999999999,
        "WX-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B142",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "LIVE": 1.1700000000000002,
        "ROOF": 0.9099999999999999,
        "WY+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B143",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "LIVE": 1.1700000000000002,
        "ROOF": 0.9099999999999999,
        "WY-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B144",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "LIVE": 0.9099999999999999,
        "ROOF": 1.1700000000000002,
        "WX+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B145",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "LIVE": 0.9099999999999999,
        "ROOF": 1.1700000000000002,
        "WX-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B146",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "LIVE": 0.9099999999999999,
        "ROOF": 1.1700000000000002,
        "WY+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B147",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "LIVE": 0.9099999999999999,
        "ROOF": 1.1700000000000002,
        "WY-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B148",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B149",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "LIVE": 1.3
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B150",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "ROOF": 1.3
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B151",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "WX+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B152",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "WX-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B153",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "WY+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B154",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "WY-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B155",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "LIVE": 1.3,
        "ROOF": 1.1700000000000002
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B156",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "LIVE": 1.1700000000000002,
        "ROOF": 1.3
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B157",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "LIVE": 1.3,
        "WX+": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B158",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "LIVE": 1.3,
        "WX-": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B159",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "LIVE": 1.3,
        "WY+": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B160",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "LIVE": 1.3,
        "WY-": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B161",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "LIVE": 1.1700000000000002,
        "WX+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B162",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "LIVE": 1.1700000000000002,
        "WX-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B163",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "LIVE": 1.1700000000000002,
        "WY+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B164",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "LIVE": 1.1700000000000002,
        "WY-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B165",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "ROOF": 1.3,
        "WX+": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B166",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "ROOF": 1.3,
        "WX-": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B167",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "ROOF": 1.3,
        "WY+": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B168",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "ROOF": 1.3,
        "WY-": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B169",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "ROOF": 1.1700000000000002,
        "WX+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B170",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "ROOF": 1.1700000000000002,
        "WX-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B171",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "ROOF": 1.1700000000000002,
        "WY+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B172",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "ROOF": 1.1700000000000002,
        "WY-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B173",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "LIVE": 1.3,
        "ROOF": 1.1700000000000002,
        "WX+": 1.47
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B174",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "LIVE": 1.3,
        "ROOF": 1.1700000000000002,
        "WX-": 1.47
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B175",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "LIVE": 1.3,
        "ROOF": 1.1700000000000002,
        "WY+": 1.47
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B176",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "LIVE": 1.3,
        "ROOF": 1.1700000000000002,
        "WY-": 1.47
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B177",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "LIVE": 1.3,
        "ROOF": 0.9099999999999999,
        "WX+": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B178",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "LIVE": 1.3,
        "ROOF": 0.9099999999999999,
        "WX-": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B179",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "LIVE": 1.3,
        "ROOF": 0.9099999999999999,
        "WY+": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B180",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "LIVE": 1.3,
        "ROOF": 0.9099999999999999,
        "WY-": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B181",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "LIVE": 1.1700000000000002,
        "ROOF": 1.3,
        "WX+": 1.47
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B182",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "LIVE": 1.1700000000000002,
        "ROOF": 1.3,
        "WX-": 1.47
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B183",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "LIVE": 1.1700000000000002,
        "ROOF": 1.3,
        "WY+": 1.47
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B184",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "LIVE": 1.1700000000000002,
        "ROOF": 1.3,
        "WY-": 1.47
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B185",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "LIVE": 0.9099999999999999,
        "ROOF": 1.3,
        "WX+": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B186",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "LIVE": 0.9099999999999999,
        "ROOF": 1.3,
        "WX-": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B187",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "LIVE": 0.9099999999999999,
        "ROOF": 1.3,
        "WY+": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B188",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "LIVE": 0.9099999999999999,
        "ROOF": 1.3,
        "WY-": 1.8900000000000001
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B189",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "LIVE": 1.1700000000000002,
        "ROOF": 0.9099999999999999,
        "WX+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B190",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "LIVE": 1.1700000000000002,
        "ROOF": 0.9099999999999999,
        "WX-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B191",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "LIVE": 1.1700000000000002,
        "ROOF": 0.9099999999999999,
        "WY+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B192",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "LIVE": 1.1700000000000002,
        "ROOF": 0.9099999999999999,
        "WY-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B193",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "LIVE": 0.9099999999999999,
        "ROOF": 1.1700000000000002,
        "WX+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B194",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "LIVE": 0.9099999999999999,
        "ROOF": 1.1700000000000002,
        "WX-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B195",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "LIVE": 0.9099999999999999,
        "ROOF": 1.1700000000000002,
        "WY+": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-B196",
      "factors": {
        "DEAD": 0.9,
        "FINISH": 0.9,
        "WALL": 0.9,
        "PARTITION": 1.2,
        "LIVE": 0.9099999999999999,
        "ROOF": 1.1700000000000002,
        "WY-": 2.1
      },
      "kind": "linear",
      "basis": "TCVN2737"
    },
    {
      "name": "TCVN-SLS1",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS2",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "LIVE": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS3",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "ROOF": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS4",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "WX+": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS5",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "WX-": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS6",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "WY+": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS7",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "WY-": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS8",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "LIVE": 1.0,
        "ROOF": 0.9
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS9",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "LIVE": 0.9,
        "ROOF": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS10",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "LIVE": 1.0,
        "WX+": 0.9
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS11",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "LIVE": 1.0,
        "WX-": 0.9
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS12",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "LIVE": 1.0,
        "WY+": 0.9
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS13",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "LIVE": 1.0,
        "WY-": 0.9
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS14",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "LIVE": 0.9,
        "WX+": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS15",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "LIVE": 0.9,
        "WX-": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS16",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "LIVE": 0.9,
        "WY+": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS17",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "LIVE": 0.9,
        "WY-": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS18",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "ROOF": 1.0,
        "WX+": 0.9
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS19",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "ROOF": 1.0,
        "WX-": 0.9
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS20",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "ROOF": 1.0,
        "WY+": 0.9
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS21",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "ROOF": 1.0,
        "WY-": 0.9
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS22",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "ROOF": 0.9,
        "WX+": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS23",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "ROOF": 0.9,
        "WX-": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS24",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "ROOF": 0.9,
        "WY+": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS25",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "ROOF": 0.9,
        "WY-": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS26",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "LIVE": 1.0,
        "ROOF": 0.9,
        "WX+": 0.7
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS27",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "LIVE": 1.0,
        "ROOF": 0.9,
        "WX-": 0.7
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS28",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "LIVE": 1.0,
        "ROOF": 0.9,
        "WY+": 0.7
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS29",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "LIVE": 1.0,
        "ROOF": 0.9,
        "WY-": 0.7
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS30",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "LIVE": 1.0,
        "ROOF": 0.7,
        "WX+": 0.9
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS31",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "LIVE": 1.0,
        "ROOF": 0.7,
        "WX-": 0.9
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS32",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "LIVE": 1.0,
        "ROOF": 0.7,
        "WY+": 0.9
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS33",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "LIVE": 1.0,
        "ROOF": 0.7,
        "WY-": 0.9
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS34",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "LIVE": 0.9,
        "ROOF": 1.0,
        "WX+": 0.7
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS35",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "LIVE": 0.9,
        "ROOF": 1.0,
        "WX-": 0.7
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS36",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "LIVE": 0.9,
        "ROOF": 1.0,
        "WY+": 0.7
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS37",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "LIVE": 0.9,
        "ROOF": 1.0,
        "WY-": 0.7
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS38",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "LIVE": 0.7,
        "ROOF": 1.0,
        "WX+": 0.9
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS39",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "LIVE": 0.7,
        "ROOF": 1.0,
        "WX-": 0.9
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS40",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "LIVE": 0.7,
        "ROOF": 1.0,
        "WY+": 0.9
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS41",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "LIVE": 0.7,
        "ROOF": 1.0,
        "WY-": 0.9
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS42",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "LIVE": 0.9,
        "ROOF": 0.7,
        "WX+": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS43",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "LIVE": 0.9,
        "ROOF": 0.7,
        "WX-": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS44",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "LIVE": 0.9,
        "ROOF": 0.7,
        "WY+": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS45",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "LIVE": 0.9,
        "ROOF": 0.7,
        "WY-": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS46",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "LIVE": 0.7,
        "ROOF": 0.9,
        "WX+": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS47",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "LIVE": 0.7,
        "ROOF": 0.9,
        "WX-": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS48",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "LIVE": 0.7,
        "ROOF": 0.9,
        "WY+": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS49",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "LIVE": 0.7,
        "ROOF": 0.9,
        "WY-": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS50",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS51",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "LIVE": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS52",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "ROOF": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS53",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "WX+": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS54",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "WX-": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS55",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "WY+": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS56",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "WY-": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS57",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "LIVE": 1.0,
        "ROOF": 0.9
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS58",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "LIVE": 0.9,
        "ROOF": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS59",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "LIVE": 1.0,
        "WX+": 0.9
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS60",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "LIVE": 1.0,
        "WX-": 0.9
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS61",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "LIVE": 1.0,
        "WY+": 0.9
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS62",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "LIVE": 1.0,
        "WY-": 0.9
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS63",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "LIVE": 0.9,
        "WX+": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS64",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "LIVE": 0.9,
        "WX-": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS65",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "LIVE": 0.9,
        "WY+": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS66",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "LIVE": 0.9,
        "WY-": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS67",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "ROOF": 1.0,
        "WX+": 0.9
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS68",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "ROOF": 1.0,
        "WX-": 0.9
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS69",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "ROOF": 1.0,
        "WY+": 0.9
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS70",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "ROOF": 1.0,
        "WY-": 0.9
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS71",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "ROOF": 0.9,
        "WX+": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS72",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "ROOF": 0.9,
        "WX-": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS73",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "ROOF": 0.9,
        "WY+": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS74",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "ROOF": 0.9,
        "WY-": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS75",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "LIVE": 1.0,
        "ROOF": 0.9,
        "WX+": 0.7
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS76",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "LIVE": 1.0,
        "ROOF": 0.9,
        "WX-": 0.7
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS77",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "LIVE": 1.0,
        "ROOF": 0.9,
        "WY+": 0.7
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS78",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "LIVE": 1.0,
        "ROOF": 0.9,
        "WY-": 0.7
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS79",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "LIVE": 1.0,
        "ROOF": 0.7,
        "WX+": 0.9
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS80",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "LIVE": 1.0,
        "ROOF": 0.7,
        "WX-": 0.9
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS81",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "LIVE": 1.0,
        "ROOF": 0.7,
        "WY+": 0.9
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS82",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "LIVE": 1.0,
        "ROOF": 0.7,
        "WY-": 0.9
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS83",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "LIVE": 0.9,
        "ROOF": 1.0,
        "WX+": 0.7
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS84",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "LIVE": 0.9,
        "ROOF": 1.0,
        "WX-": 0.7
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS85",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "LIVE": 0.9,
        "ROOF": 1.0,
        "WY+": 0.7
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS86",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "LIVE": 0.9,
        "ROOF": 1.0,
        "WY-": 0.7
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS87",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "LIVE": 0.7,
        "ROOF": 1.0,
        "WX+": 0.9
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS88",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "LIVE": 0.7,
        "ROOF": 1.0,
        "WX-": 0.9
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS89",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "LIVE": 0.7,
        "ROOF": 1.0,
        "WY+": 0.9
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS90",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "LIVE": 0.7,
        "ROOF": 1.0,
        "WY-": 0.9
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS91",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "LIVE": 0.9,
        "ROOF": 0.7,
        "WX+": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS92",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "LIVE": 0.9,
        "ROOF": 0.7,
        "WX-": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS93",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "LIVE": 0.9,
        "ROOF": 0.7,
        "WY+": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS94",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "LIVE": 0.9,
        "ROOF": 0.7,
        "WY-": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS95",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "LIVE": 0.7,
        "ROOF": 0.9,
        "WX+": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS96",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "LIVE": 0.7,
        "ROOF": 0.9,
        "WX-": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS97",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "LIVE": 0.7,
        "ROOF": 0.9,
        "WY+": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLS98",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "LIVE": 0.7,
        "ROOF": 0.9,
        "WY-": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLSL1",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLSL2",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLSL3",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "LIVE": 0.35
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLSL4",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "LIVE": 0.33249999999999996
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "TCVN-SLSL5",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 0.95,
        "LIVE": 0.35
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "SEIS0",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "LIVE": 0.3,
        "EQ0": 1.0
      },
      "kind": "linear",
      "basis": null
    },
    {
      "name": "SEIS",
      "factors": {
        "DEAD": 1.0,
        "FINISH": 1.0,
        "WALL": 1.0,
        "PARTITION": 1.0,
        "LIVE": 0.3,
        "EQ": 1.0
      },
      "kind": "linear",
      "basis": null
    }
  ],
  "line_springs": [],
  "area_springs": [],
  "frame_design": {
    "C001": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C011": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C021": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C101": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C111": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C121": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C201": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C211": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C221": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C301": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C311": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C321": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX001": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX101a": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX101b": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX201": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX011": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX111a": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX111b": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX211": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX021": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX121a": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX121b": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX221": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BY001": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BY011": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BY101": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BY111": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BY201": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BY211": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BY301": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BY311": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BS01": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BS11": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C002": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C012": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C022": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C102": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C112": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C122": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C202": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C212": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C222": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C302": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C312": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C322": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX002": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX102a": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX102b": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX202": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX012": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX112a": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX112b": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX212": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX022": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX122a": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX122b": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX222": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BY002": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BY012": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BY102": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BY112": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BY202": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BY212": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BY302": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BY312": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BS02": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BS12": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BC12": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BC22": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BE2": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C003": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C013": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C023": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C103": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C113": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C123": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C203": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C213": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C223": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C303": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C313": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C323": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX003": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX103a": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX103b": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX203": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX013": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX113a": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX113b": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX213": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX023": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX123a": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX123b": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX223": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BY003": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BY013": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BY103": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BY113": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BY203": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BY213": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BY303": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BY313": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BS03": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BS13": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BC13": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BC23": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BE3": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C004": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C014": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C024": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C104": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C114": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C124": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C204": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C214": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C224": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C304": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C314": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C324": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX004": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX104a": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX104b": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX204": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX014": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX114a": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX114b": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX214": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX024": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX124a": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX124b": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX224": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BY004": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BY014": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BY104": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BY114": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BY204": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BY214": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BY304": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BY314": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BS04": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BS14": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BC14": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BC24": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BE4": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C005": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C015": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C025": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C105": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C115": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C125": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C205": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C215": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "C225": {
      "k_major": 1.2,
      "k_minor": 1.2,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "column",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": false,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX005": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX105a": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX105b": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX015": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX115a": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX115b": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX025": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX125a": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BX125b": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BY005": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BY015": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BY105": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BY115": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BY205": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BY215": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BS05": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    },
    "BS15": {
      "k_major": 1.0,
      "k_minor": 1.0,
      "k_ltb": 1.0,
      "l_major": 1.0,
      "l_minor": 1.0,
      "l_ltb": 1.0,
      "member_type": "beam",
      "C1": null,
      "Cb": null,
      "ltb_restrained": false,
      "braced_major": false,
      "braced_minor": false,
      "warping_i": "auto",
      "warping_j": "auto",
      "gamma_c": 1.0,
      "ltb_load_flange": "top",
      "psi_b": null,
      "phi_ef": null,
      "compatibility_torsion": true,
      "delta_s_major": null,
      "delta_s_minor": null,
      "beta_dns": null,
      "long_term_share": null
    }
  },
  "link_properties": [],
  "links": [],
  "groups": [],
  "diaphragms": [
    {
      "name": "F1",
      "nodes": [
        "N001",
        "N011",
        "N021",
        "N101",
        "N111",
        "N121",
        "N201",
        "N211",
        "N221",
        "N301",
        "N311",
        "N321",
        "M01",
        "M11",
        "M21"
      ]
    },
    {
      "name": "F2",
      "nodes": [
        "N002",
        "N012",
        "N022",
        "N102",
        "N112",
        "N122",
        "N202",
        "N212",
        "N222",
        "N302",
        "N312",
        "N322",
        "M02",
        "M12",
        "M22",
        "E12",
        "E22"
      ]
    },
    {
      "name": "F3",
      "nodes": [
        "N003",
        "N013",
        "N023",
        "N103",
        "N113",
        "N123",
        "N203",
        "N213",
        "N223",
        "N303",
        "N313",
        "N323",
        "M03",
        "M13",
        "M23",
        "E13",
        "E23"
      ]
    },
    {
      "name": "F4",
      "nodes": [
        "N004",
        "N014",
        "N024",
        "N104",
        "N114",
        "N124",
        "N204",
        "N214",
        "N224",
        "N304",
        "N314",
        "N324",
        "M04",
        "M14",
        "M24",
        "E14",
        "E24"
      ]
    },
    {
      "name": "F5",
      "nodes": [
        "N005",
        "N015",
        "N025",
        "N105",
        "N115",
        "N125",
        "N205",
        "N215",
        "N225",
        "M05",
        "M15",
        "M25"
      ]
    }
  ],
  "mass_source": {
    "elements": false,
    "loads": {
      "DEAD": 1.0,
      "FINISH": 1.0,
      "WALL": 1.0,
      "PARTITION": 1.0,
      "LIVE": 0.24
    }
  },
  "n_modes": 15,
  "spectra": [
    {
      "name": "TCVN",
      "kind": "tcvn9386",
      "ag": 0.08,
      "ground": "C",
      "shape": 1,
      "q": 3.9,
      "beta": 0.2,
      "points": [],
      "soil": null,
      "SDS": null,
      "SD1": null,
      "TL": null
    }
  ],
  "spectrum_cases": [
    {
      "name": "EQ0",
      "spectra": {
        "X": [
          "TCVN",
          1.0
        ],
        "Y": [
          "TCVN",
          1.0
        ]
      },
      "modal": "CQC",
      "damping": 0.05,
      "directional": "100+30",
      "eccentricity": 0.0,
      "qd": null,
      "nu": 0.5,
      "nonstructural": "brittle"
    },
    {
      "name": "EQ",
      "spectra": {
        "X": [
          "TCVN",
          1.0
        ],
        "Y": [
          "TCVN",
          1.0
        ]
      },
      "modal": "CQC",
      "damping": 0.05,
      "directional": "100+30",
      "eccentricity": 0.05,
      "qd": null,
      "nu": 0.5,
      "nonstructural": "brittle"
    }
  ]
}