# Test fixtures

`*_LOSC_4_V2-1126259446-32.hdf5` (LIGO strain around GW150914) and `GW150914_4_template.hdf5`
were copied unmodified from https://github.com/gwosc-tutorial/LOSC_Event_tutorial (commit 557a873),
a public copy of the GWOSC tutorial. Data: LIGO Scientific Collaboration and Virgo Collaboration,
Gravitational Wave Open Science Center (gwosc.org), released under CC BY 4.0. They have not been
checked against files downloaded directly from GWOSC.

`gwosc_strain_files_GW170817.json` is an excerpt of the GWOSC API v2 response for
`event-versions/GW170817-v1/strain-files`, transcribed from a stored copy of the page.
The `event-versions` list used in tests is a hand-written schema stand-in, NOT a recording.

`*-1135136334-32.hdf5` (LIGO strain around GW151226), same repository, commit and licence.

`gwosc_strain_files_GW150914_v2.json` reproduces the entries of the live API response for
`event-versions/GW150914-v2/strain-files` read on 2027-01-02, merged from its two pages into one.
