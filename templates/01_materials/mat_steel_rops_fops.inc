#RADIOSS STARTER
##==============================================================================
## Verified ROPS & FOPS Steel Material & Ductile BIQUAD Failure Library
## Unit System: kg - mm - ms (Force=kN, Stress/Modulus=GPa, Energy=J)
##
## IMPORTANT:
##   - For FOPS dynamic impact: keep Cowper-Symonds strain-rate ON (c > 0 below)
##   - For ROPS quasi-static  : set c = 0.0, EPS_DOT_0 = 0.0, ICC = 0, Fsmooth = 0
##                              (or auto-generate both via clean_cab_radioss.py --write-mat-prop)
##==============================================================================
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
## Mesh-size regularization curve for /FAIL/BIQUAD (EL_REF = 5.0 mm)
/FUNCT/1010
BIQUAD_Mesh_Scale_ELREF5
#                  X                   Y
                 2.0                1.35
                 4.0                1.08
                 5.0                1.00
                 8.0                0.84
                12.0                0.72
                20.0                0.60
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
## MAT 1: Q235 (FOPS strain-rate ON; for ROPS set c=0, EPS_DOT_0=0, ICC=0, Fsmooth=0)
/MAT/PLAS_JOHNS/1
Q235
#              RHO_I
        7.800000E-06
#                  E                  Nu     Iflag        VP                Pmin
            212.0000               0.288         1
#              SIG_Y                 UTS                EUTS           EPS_p_max            SIG_max0
              0.3000              0.4600              0.2500        1.000000E+30
#                  c           EPS_DOT_0       ICC   Fsmooth               F_cut               Chard
              0.0400              0.0010         1         1              1.0000                    
#                  m              T_melt              rhoC_p                 T_r

#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
## MAT 2: Q355
/MAT/PLAS_JOHNS/2
Q355
#              RHO_I
        7.850000E-06
#                  E                  Nu     Iflag        VP                Pmin
            206.0000               0.280         1
#              SIG_Y                 UTS                EUTS           EPS_p_max            SIG_max0
              0.3800              0.5500              0.2500        1.000000E+30
#                  c           EPS_DOT_0       ICC   Fsmooth               F_cut               Chard
              0.0350              0.0010         1         1              1.0000                    
#                  m              T_melt              rhoC_p                 T_r

#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
## MAT 3: Elastic steel for DLV / rigid ROPS loading plates (NEVER attach /FAIL/BIQUAD!)
/MAT/ELAST/3
Q235e_Elastic_DLV_Rig
#              RHO_I
        7.800000E-06
#                  E                  nu
            212.0000               0.288
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
## MAT 4: BS600 high-strength steel
/MAT/PLAS_JOHNS/4
BS600
#              RHO_I
        7.850000E-06
#                  E                  Nu     Iflag        VP                Pmin
            206.0000               0.280         1
#              SIG_Y                 UTS                EUTS           EPS_p_max            SIG_max0
              0.6000              0.6500              0.1500        1.000000E+30
#                  c           EPS_DOT_0       ICC   Fsmooth               F_cut               Chard
              0.0250              0.0010         1         1              1.0000                    
#                  m              T_melt              rhoC_p                 T_r

#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
## MAT 5: BS700 high-strength steel
/MAT/PLAS_JOHNS/5
BS700
#              RHO_I
        7.850000E-06
#                  E                  Nu     Iflag        VP                Pmin
            206.0000               0.280         1
#              SIG_Y                 UTS                EUTS           EPS_p_max            SIG_max0
              0.7000              0.7500              0.1500        1.000000E+30
#                  c           EPS_DOT_0       ICC   Fsmooth               F_cut               Chard
              0.0200              0.0010         1         1              1.0000                    
#                  m              T_melt              rhoC_p                 T_r

#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
## Ductile /FAIL/BIQUAD (exact 100-col Card 2: 10 blanks cols 61-70 before FCT_IDEL=1010 cols 71-80!)
/FAIL/BIQUAD/1
#                 C1                  C2                  C3                  C4                  C5
              1.2000              0.6000              0.4500              0.4800              0.8500
#        P_THICKFAIL    M_FLAG    S_FLAG          INST_START            FCT_IDEL              EI_REF
              0.8000         0         1              0.0000                1010              5.0000
#              ICOUP               DCRIT                 EXP    FAILIP
                   0              0.0000              1.0000         1
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/FAIL/BIQUAD/2
#                 C1                  C2                  C3                  C4                  C5
              0.9500              0.4800              0.3500              0.3800              0.6800
#        P_THICKFAIL    M_FLAG    S_FLAG          INST_START            FCT_IDEL              EI_REF
              0.8000         0         1              0.0000                1010              5.0000
#              ICOUP               DCRIT                 EXP    FAILIP
                   0              0.0000              1.0000         1
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/FAIL/BIQUAD/4
#                 C1                  C2                  C3                  C4                  C5
              0.6500              0.3200              0.2200              0.2500              0.4500
#        P_THICKFAIL    M_FLAG    S_FLAG          INST_START            FCT_IDEL              EI_REF
              0.8000         0         1              0.0000                1010              5.0000
#              ICOUP               DCRIT                 EXP    FAILIP
                   0              0.0000              1.0000         1
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/FAIL/BIQUAD/5
#                 C1                  C2                  C3                  C4                  C5
              0.5200              0.2600              0.1800              0.2000              0.3600
#        P_THICKFAIL    M_FLAG    S_FLAG          INST_START            FCT_IDEL              EI_REF
              0.8000         0         1              0.0000                1010              5.0000
#              ICOUP               DCRIT                 EXP    FAILIP
                   0              0.0000              1.0000         1
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/END
