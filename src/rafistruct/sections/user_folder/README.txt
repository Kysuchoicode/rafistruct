RafiStruct: your own section tables
===================================

Copy your CSV files into this folder. Each file is one table, named after the file: "KS.csv"
appears in RafiStruct as "KS". Then press "Reload" in Define > Frame Sections > Import from
Library, or start RafiStruct again.

Quick start: copy "_template.csv", give the copy a new name without "_" at the start, replace the
example row with your sections and save it as "CSV UTF-8". Files that start with "_" are ignored.

Only doubly symmetric I and H sections. Check that you are allowed to use the data.

Columns (first line of the file, any order; upper and lower case matter)
------------------------------------------------------------------------
Axis 3 is the major (strong) axis, axis 2 the minor axis.

  designation   name of the section, for example UC 152x152x37     required
  mass          mass, kg/m                                         required
  h             depth, mm                                          required
  b             flange width, mm                                   required
  tw            web thickness, mm                                  required
  tf            flange thickness, mm                               required
  r             root radius, mm (0 for welded sections)            required
  A             area, mm2                      cm2 x 100           required
  I3            second moment of area, major axis, mm4   cm4 x 10000      required
  Wel3          elastic modulus, major axis, mm3         cm3 x 1000       required
  Wpl3          plastic modulus, major axis, mm3         cm3 x 1000       required
  I2            second moment of area, minor axis, mm4   cm4 x 10000      required
  Wel2          elastic modulus, minor axis, mm3         cm3 x 1000       required
  Wpl2          plastic modulus, minor axis, mm3         cm3 x 1000       required
  J             torsion constant, mm4                    cm4 x 10000      required
  Iw            warping constant, mm6                    cm6 x 1000000    required
  alias         a second name for the same section                 optional
  family        group, for example UB, UC, H                       optional
  page          page of your source document                       optional

Numbers
-------
Write 12.5 when the columns are separated by commas. When they are separated by semicolons (Excel
with European settings), 12.5 and 12,5 are both accepted. Do not use thousands separators.

RafiStruct refuses a file with a missing column, a missing number or a repeated name, and says which
line is wrong. It warns when a property does not fit the dimensions of its row, which usually means a
wrong unit or two swapped columns.
