# Reference files

- `opensees/`: results of OpenSees for every model of `verification/opensees_benchmark.py`, see its README.

## Text files (`.s2k`)

`M1.s2k`, `table_rows.s2k` and `nonprismatic_rows.s2k` are samples of the exchange format. `tests/test_s2k.py` uses them to check that the names of
the tables and fields that RafiStruct reads and writes are right. They hold no results. The samples and this test are not in the
public copy of the repository.
