# Data architecture

Bronze stores immutable NHANES XPTs and a source manifest. Silver projects validated
columns into Parquet, preserving official units. dbt builds and tests Gold models
in DuckDB. The use of a demographic spine allows missing components to remain
visible and preserves the interview population for design-based subsetting.
R reads the complete spine with analytic variables and constructs the positive-weight
designs before evaluating eligible adult domains. The published BI layer uses one
estimate per indicator, grouping and group, with each interval and reliability decision.

```mermaid
erDiagram
    DIM_PARTICIPANT ||--o| STG_BMX : "SEQN"
    DIM_PARTICIPANT ||--o| STG_BPXO : "SEQN"
    DIM_PARTICIPANT ||--o| STG_DIQ : "SEQN"
    DIM_PARTICIPANT ||--o| STG_FASTQX : "SEQN"
    DIM_PARTICIPANT ||--o| STG_GHB : "SEQN"
    DIM_PARTICIPANT ||--o| STG_GLU : "SEQN"
    DIM_PARTICIPANT ||--o| STG_HDL : "SEQN"
    DIM_PARTICIPANT ||--o| STG_TCHOL : "SEQN"
    DIM_PARTICIPANT ||--|| MART_CARDIOMETABOLIC : "SEQN"
    DIM_PARTICIPANT {
        int seqn PK
        int age
        int strata
        int psu
    }
    MART_CARDIOMETABOLIC {
        int seqn PK
        double bmi
        double hba1c
        double systolic
    }
```

The diagram gives logical component relationships. The [data dictionary](data_dictionary.md)
documents the physical model names, units and optional variables. Aggregate results
are exported as typed Parquet or compatible CSV. The published release contains
only tables, figures and metadata at aggregate grain.
