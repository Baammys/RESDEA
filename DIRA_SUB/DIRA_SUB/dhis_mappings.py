# DHIS2 Metadata Mappings for RESDEA

DHIS_BASE_URL = "https://dhis-ace5.ecews.org"
DHIS_AUTH = ("ACE5_Lagos", "Pass@word1")

# Category Option Combos for Gender x Age:
# Gender_x_(<1.1-4.5-9.10-14.15-19.20-24.25-29.30-34.35-39.40-44.45-49.50+)
GENDER_AGE_COCS = {
    "Female, 1-4.years": "VB7ZzlkRMEv",
    "Female, 10-14.years": "QsYyPdwuXOT",
    "Female, 15-19.years": "IuRX3zrLuW1",
    "Female, 20-24.years": "aQgjw2OOz4x",
    "Female, 25-29.years": "pzpPmZOWdzF",
    "Female, 30-34.years": "BQgSh2wdUZZ",
    "Female, 35-39.years": "c6HLhOGP5H7",
    "Female, 40-44.years": "jJIJmnbNzCi",
    "Female, 45-49.years": "B9geelIggFQ",
    "Female, 5-9.years": "NiKluIE1BQK",
    "Female, 50+.years": "SduRucerkxT",
    "Female, <1.year": "ApkUXSVofPk",
    "Male, 1-4.years": "wOl80kG9OXe",
    "Male, 10-14.years": "AvRM3vovQnO",
    "Male, 15-19.years": "Ta9O3OkiZJu",
    "Male, 20-24.years": "dwJOAmcqa7j",
    "Male, 25-29.years": "xWrV51ClM08",
    "Male, 30-34.years": "cWs2beH3Jgg",
    "Male, 35-39.years": "fGi4tUnbC6c",
    "Male, 40-44.years": "wKUZA7HUhPa",
    "Male, 45-49.years": "VAVMFjFr1up",
    "Male, 5-9.years": "GJMfXXj365Z",
    "Male, 50+.years": "yL6Nqvp8PTA",
    "Male, <1.year": "uz9Blq9akyI"
}

# Category Option Combos for ART MSF:
# (<1/1-4/5-9/10-14/15-19/20-24/25-49/50+)/Gender
ART_MSF_COCS = {
    "Female, <1": "frvf327rlqP",
    "Male, <1": "HHQFqfx32TF",
    "Female, 1-4": "Bhf2Y5lUMbS",
    "Male, 1-4": "djyQ94l2DEC",
    "Female, 5-9": "NVj8xewy7HZ",
    "Male, 5-9": "GIHqza4YsB3",
    "Female, 10-14": "Sg0zSn5t0tk",
    "Male, 10-14": "Btq3yigVOFG",
    "Female, 15-19": "orfFNfxWAod",
    "Male, 15-19": "sJ1Wu7L4KUJ",
    "Female, 20-24": "hhH4vPBiuqR",
    "Male, 20-24": "fzg9aWCIvKV",
    "Female, 25-49": "zlmIx6PU9gy",
    "Male, 25-49": "VBLDw9x4pX1",
    "Female, 50+": "CrSF3Q1TLaH",
    "Male, 50+": "Acmq9qb9g9A"
}

# Standard Age Categories for DPT (matches columns in dpt sheet)
DPT_AGE_COLUMNS = [
    "<1.year", "1-4.years", "5-9.years", "10-14.years", "15-19.years",
    "20-24.years", "25-29.years", "30-34.years", "35-39.years",
    "40-44.years", "45-49.years", "50+.years"
]

# Standard Age Categories for MSF (matches rows in Summary sheet)
MSF_AGE_ROWS = [
    "1-4", "5-9", "10-14", "15-19", "20-24", "25-49", "50+"
]

# DPT HTS Indicator Data Elements (26 indicators: 13 TST + 13 TST_POS)
DPT_HTS_ELEMENTS = {
    "DR HTS_TST. OPD Testing (Standalone)": "lyNk6lX0smX",
    "DR HTS_TST. Inpatient_v22": "WWbO4np0swr",
    "DR HTS_TST. Malnutrition_v22": "PvHuZWCevJZ",
    "DR HTS_TST. Other PITC": "xoRNwK2MIex",
    "DR HTS_TST. Pediatrics Clinic": "GqAq3YlBhyR",
    "DR HTS_TST. STI Clinic": "xdpaMVzb6xN",
    "DR HTS_TST. VCT": "nE5flt5FVXv",
    "DR HTS_TST. Blood bank": "vYjGtETHRvO",
    "DR HTS_TST. FP site": "T2n60F8LTgq",
    "DR HTS_TST. OVC": "OTpPvfiUcBE",
    "DR HTS_TST. Mobile": "XKrfXfPtFdG",
    "DR HTS_TST. Emergency": "nONpiJbsA7m",
    "DR HTS_TST. Other Community": "fDwfsOL8JXU",
    "DR HTS_TST_POS. OPD Testing (Standalone)": "kI9fa4lodHu",
    "DR HTS_TST_POS. Inpatient_v22": "zzBcIkPAJKP",
    "DR HTS_TST_POS. Malnutrition_v22": "ho7UJs5oivx",
    "DR HTS_TST_POS. Other PITC": "PR7aePW2wgk",
    "DR HTS_TST_POS. Pediatrics Clinic": "Z2evD9IzAST",
    "DR HTS_TST_POS. STI Clinic_v22": "A0vucL5C4jV",
    "DR HTS_TST_POS. VCT_v23": "vqruvFv71wv",
    "DR HTS_TST_POS. Blood bank": "fNvqqj031F3",
    "DR HTS_TST_POS. FP site": "JvTGZZdeNIg",
    "DR HTS_TST_POS. OVC": "EHVxWw7nWK4",
    "DR HTS_TST_POS. Mobile": "Uc86ysi6NL9",
    "DR HTS_TST_POS. Emergency": "MK19rvvoCn6",
    "DR HTS_TST_POS. Other Community": "t6YABYM8Q6W"
}

# DPT Index Indicator Data Elements (28 indicators: 14 Facility + 14 Community)
DPT_INDEX_ELEMENTS = {
    # Facility Index (14)
    "DR Facility Index - Index cases offered Index Counselling & Testing (ICT)_v22": "Xpk2uR8YUOh",
    "DR Facility Index - Index cases accepted Index Counselling & Testing (ICT)_v22": "zbhCE5sgLKJ",
    "DR Facility Index - Number of contacts (Partners) elicited_v22": "tTtCtVNlu4M",
    "DR Facility Index - Number of contacts (Biological children) enumerated_v22": "XdbYDmTUCSZ",
    "DR Facility Index - Contacts tested: New positive (partner)": "dDoelnYTf5G",
    "DR Facility Index - Contacts tested: New positive (Biological children)": "WIGzKiC5dEb",
    "DR Facility Index - Contacts tested: New negative (partner)": "FXEnNKZntVU",
    "DR Facility Index - Contacts tested: New negative (Biological children)": "lPmuO0GLPeU",
    "DR Facility Index - Contacts identified as known positive (partner)": "RohIuD6qYOv",
    "DR Facility Index - Contacts identified as known positive (Biological children)": "TfHUFvTcAip",
    "DR Facility Index - Contacts identified as known negative (partner)": "uZT8W4V69wa",
    "DR Facility Index - Contacts identified as known negative (Biological children)": "J4T7YSXdNxl",
    "DR Facility Index - Number of HIV-positive partners who were successfully enrolled in HIV care and treatment_v22": "CdNSo43DRTY",
    "DR Facility Index - Number of HIV-positive biological children who were successfully enrolled in HIV care and treatment_v22": "ZVE8YbGKNJC",
    # Community Index (14)
    "DR Community Index - Index cases offered Index Counselling & Testing (ICT)_v22": "hk52yEBLQTp",
    "DR Community Index - Index cases accepted Index Counselling & Testing (ICT)_v22": "aTEqtogrJdQ",
    "DR Community Index - Number of contacts (Partners) elicited_v22": "w0Vc02PgTWL",
    "DR Community Index - Number of contacts (Biological children) enumerated_v22": "g9f9GKrwFS8",
    "DR Community Index - Contacts tested: New positive (partner)": "yWT0CQFiAS2",
    "DR Community Index - Contacts tested: New positive (Biological children)": "QHrQ4ce0Wpd",
    "DR Community Index - Contacts tested: New negative (partner)": "o1WxwbSbtPT",
    "DR Community Index - Contacts tested: New negative (Biological children)": "rrl9Ge5E44P",
    "DR Community Index - Contacts identified as known positive (partner)": "FvNdxw8OnFg",
    "DR Community Index - Contacts identified as known positive (Biological children)": "HEC6UAvLTNP",
    "DR Community Index - Contacts identified as known negative (partner)": "akxUyKJdBtO",
    "DR Community Index - Contacts identified as known negative (Biological children)": "JB3K1c7JQlw",
    "DR Community Index - Number of HIV-positive partners who were successfully enrolled in HIV care and treatment_v22": "lG6tpquOFOx",
    "DR Community Index - Number of HIV-positive biological children who were successfully enrolled in HIV care and treatment_v22": "eyHjBY5OFgC"
}

# Dataset UIDs
DATASET_MAP = {
    "DPT": "xoIhfPc5GIB",             # Weekly Performance Tracker / DPT
    "WPT": "xoIhfPc5GIB",             # Weekly Performance Tracker
    "WEEKLY": "xoIhfPc5GIB",          # Weekly Performance Tracker
    "MSF": "dwbgVttOIR4",             # Default MSF (National HTS MSF v25) or Combined
    "MSF_ALL": "dwbgVttOIR4",         # Combined Monthly Summary Forms
    "MONTHLY": "dwbgVttOIR4",         # Monthly Summary Forms
    "HTS_MSF": "dwbgVttOIR4",         # National HTS MSF v25
    "ART_MSF": "MXCXcyumgcY",         # National ART MSF v25
    "TB_MSF": "zf31tUguxN1",          # ECEWS TB MSF New
    "PMTCT_MSF": "A7PWc1d17jv",       # National PMTCT MSF v25
    "INDEX_MSF": "LacLt5fo2WD",       # ECEWS Index Testing MSF
    "PREP_PEP": "ZmimC9tHIBZ"         # PrEP & PEP Monthly Summary Form v25
}

# Import detailed MSF schemas from dhis_msf_mappings
try:
    from dhis_msf_mappings import (
        HTS_MSF_ELEMENTS, HTS_MSF_COCS,
        TB_MSF_ELEMENTS, TB_MSF_COCS,
        PMTCT_MSF_ELEMENTS, PMTCT_MSF_COCS,
        INDEX_MSF_ELEMENTS, INDEX_MSF_COCS,
        ART_REAL_MSF_ELEMENTS, ART_REAL_MSF_COCS
    )
except ImportError:
    HTS_MSF_ELEMENTS, HTS_MSF_COCS = {}, {}
    TB_MSF_ELEMENTS, TB_MSF_COCS = {}, {}
    PMTCT_MSF_ELEMENTS, PMTCT_MSF_COCS = {}, {}
    INDEX_MSF_ELEMENTS, INDEX_MSF_COCS = {}, {}
    ART_REAL_MSF_ELEMENTS, ART_REAL_MSF_COCS = {}, {}

# Facility to OrgUnit UID Map (Lagos Facilities)
FACILITY_ORGUNIT_MAP = {
    "Ahamadiyya Muslim Hospital": "IFpqyNdNnmD",
    "Ajara Primary Health Centre": "nKux5R1vdM1",
    "Ajeromi General Hospital": "cdiysG1gJxB",
    "Akere Primary Health Centre": "HjKmogbQHjj",
    "Akerele Primary Health Centre": "HrufP4q0czn",
    "All Souls Hospital": "neoiwSTeo9S",
    "Amukoko Primary Health Centre": "AVA2epDCz7e",
    "Apa Primary Health Centre": "y4MjkfcaPcH",
    "Apapa General Hospital": "oVKd3PIR7P3",
    "Badagry General Hospital": "svTGo3g8wJZ",
    "Baruwa Primary Health Centre": "Wq8RFXfRVqe",
    "Coker Aguda Primary Health Centre": "hvemDUjfaDQ",
    "DEETAB Hospital": "cnJgPohvrD1",
    "Dunia Hospital": "Jw8P52fkMwO",
    "Ejire Primary Health Centre": "FbSta1PdeQX",
    "Faleti Medical Centre": "Gi4F8siGrdz",
    "Gbagada General Hospital": "fqAwkY6COyK",
    "General Hospital Ijede": "UA7HXAwIiNx",
    "General Hospital Ikorodu": "Ixg0hu8LEQo",
    "Harvey Road General Hospital": "WxjYJetleur",
    "Iba Primary Health Centre": "ldfBQrQlnP9",
    "Ibafon Primary Health Centre": "GwJWwtLkrma",
    "Iga Idugaran Primary Health Centre": "vCmJrU6LJSL",
    "Ijanikin Primary Health Centre": "IY5s1Hu2s4U",
    "Ijora Primary Health Centre": "jsvJackznjb",
    "Ilado PHC": "nwxE7KpJ1wi",
    "Ketu Primary Health Centre": "RSh9AhLCRwN",
    "Lagos General Hospital": "Lyb1eki1I1i",
    "Lagos Island Maternity Hospital": "BxmJZ1zjon9",
    "Lagos State Mainland Hospital": "XJ0aBKi17rc",
    "Layeni Primary Health Centre": "Kb0iRjZA3yB",
    "MAYFAIR Medical Centre": "A8eZ1ce9VJi",
    "Massey Street Children's Hospital": "UJaEsVYXiPT",
    "Mobonike Hospital": "jOPoOHmIfKS",
    "Nigerian Institute of Medical Research (NIMR)": "MMWnjBXU6v3",
    "Nigerian Institute of Medical Research": "MMWnjBXU6v3",
    "NIMR": "MMWnjBXU6v3",
    "Odunbaku Primary Health Centre": "JhMcu3d2hTv",
    "Ojo Primary Health Centre": "OykwgByV9St",
    "Olojowon Primary Health Centre": "HXpLqjWz2yQ",
    "Onikan General Hospital": "DVFtxBxSCAF",
    "Orile Agege General Hospital": "bSN0684U9Rs",
    "Oyem's Hospital": "ykQ5uffVsLZ",
    "Powerline Primary Health Centre": "PBJaN6El95d",
    "Promise Medical Centre": "rdXLxVkZPfm",
    "RCCG-RedeemAid Programme Action Committee CSO (Lagos)": "Demp1bywjZ2",
    "Randle General Hospital": "GJza5iwSb55",
    "Sacred Heart Clinic": "kkwsXfHuJVl",
    "Sango Primary Health Centre": "LsThjzjP3Fj",
    "Seme Primary Health Centre": "PVyXEQdUCJl",
    "Shomolu GH": "wny8jtyWnpT",
    "Simpson Primary Health Centre": "KwjKxT3sNfh",
    "St Raphael Divine Mercy Specialist Hospital": "InpG2rEIGcJ",
    "St. Milla Hospital": "nTNLJPvWWBM",
    "Sura Primary Health Centre": "YrnpgUzNRCX",
    "Tolu Primary Health Centre": "m5imHG3umvY",
    "Unita Hospital": "CsO20nr8zaX"
}
