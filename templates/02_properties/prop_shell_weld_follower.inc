#RADIOSS STARTER
##==============================================================================
## Standardized ROPS & FOPS Properties + Off-Axis Seam-Weld Skew
## Unit System: kg - mm - ms | Exact 100-column layout (0 x WARNING 100214/100217)
##==============================================================================
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/SKEW/FIX/909
Skew_SeamWeld_OffAxis
#                 Ox                  Oy                  Oz
            0.000000            0.000000            0.000000
#                 X1                  Y1                  Z1
            0.300000            0.700000            0.648074
#                 X2                  Y2                  Z2
            0.919145           -0.393919            0.000000
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
## QEPH large-strain shell properties (Ishell=24, Ismstr=4, Ish3n=2, N=5, Ithick=1, Iplas=1)
## NOTE: 10-space blank in Card 3 cols 61-70 before Ithick (71-80) and Iplas (81-90)!
/PROP/SHELL/1
t3
#   Ishell    Ismstr     Ish3n    Idrill    Ipinch                  P_Thick_Fail
        24         4         2         0                                        
#                 Hm                  Hf                  Hr                  Dm                  Dn

#        N                         Thick              Ashear              Ithick     Iplas      Ipos
         5                        3.0000                                       1         1          
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/PROP/SHELL/2
t4
#   Ishell    Ismstr     Ish3n    Idrill    Ipinch                  P_Thick_Fail
        24         4         2         0                                        
#                 Hm                  Hf                  Hr                  Dm                  Dn

#        N                         Thick              Ashear              Ithick     Iplas      Ipos
         5                        4.0000                                       1         1          
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/PROP/SHELL/3
t2
#   Ishell    Ismstr     Ish3n    Idrill    Ipinch                  P_Thick_Fail
        24         4         2         0                                        
#                 Hm                  Hf                  Hr                  Dm                  Dn

#        N                         Thick              Ashear              Ithick     Iplas      Ipos
         5                        2.0000                                       1         1          
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/PROP/SHELL/4
t6
#   Ishell    Ismstr     Ish3n    Idrill    Ipinch                  P_Thick_Fail
        24         4         2         0                                        
#                 Hm                  Hf                  Hr                  Dm                  Dn

#        N                         Thick              Ashear              Ithick     Iplas      Ipos
         5                        6.0000                                       1         1          
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/PROP/SHELL/5
t2p5
#   Ishell    Ismstr     Ish3n    Idrill    Ipinch                  P_Thick_Fail
        24         4         2         0                                        
#                 Hm                  Hf                  Hr                  Dm                  Dn

#        N                         Thick              Ashear              Ithick     Iplas      Ipos
         5                        2.5000                                       1         1          
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/PROP/SHELL/6
t12
#   Ishell    Ismstr     Ish3n    Idrill    Ipinch                  P_Thick_Fail
        24         4         2         0                                        
#                 Hm                  Hf                  Hr                  Dm                  Dn

#        N                         Thick              Ashear              Ithick     Iplas      Ipos
         5                       12.0000                                       1         1          
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/PROP/SHELL/7
t8
#   Ishell    Ismstr     Ish3n    Idrill    Ipinch                  P_Thick_Fail
        24         4         2         0                                        
#                 Hm                  Hf                  Hr                  Dm                  Dn

#        N                         Thick              Ashear              Ithick     Iplas      Ipos
         5                        8.0000                                       1         1          
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/PROP/SHELL/8
t10
#   Ishell    Ismstr     Ish3n    Idrill    Ipinch                  P_Thick_Fail
        24         4         2         0                                        
#                 Hm                  Hf                  Hr                  Dm                  Dn

#        N                         Thick              Ashear              Ithick     Iplas      Ipos
         5                       10.0000                                       1         1          
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/PROP/SHELL/12
t5
#   Ishell    Ismstr     Ish3n    Idrill    Ipinch                  P_Thick_Fail
        24         4         2         0                                        
#                 Hm                  Hf                  Hr                  Dm                  Dn

#        N                         Thick              Ashear              Ithick     Iplas      Ipos
         5                        5.0000                                       1         1          
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
## 1D Seam-Weld Spring (skew_ID=909, Inertia=0.05, DeltaMin/Max cleared to 0.0!)
/PROP/SPR_BEAM/9
SeamWeld_SPR_BEAM_9
#               Mass             Inertia   skew_ID   sens_ID    Isflag     Ifail     Ileng    Ifail2
              0.0015                0.05       909                   0         0         0         0
#                  K                   C                   A                   B                   D
            500.0000              0.0000              0.0000              0.0000              0.0000
#   fct_ID         H   fct_ID2   fct_ID3   fct_ID4                      DeltaMin            DeltaMax
         0         1                                                              0.0000              0.0000
#                  F                   E              Ascale              Hscale
              0.0000              0.0000              0.0000
#                  K                   C                   A                   B                   D
            500.0000              0.0000              0.0000              0.0000              0.0000
#   fct_ID         H   fct_ID2   fct_ID3   fct_ID4                      DeltaMin            DeltaMax
         0         1                                                              0.0000              0.0000
#                  F                   E              Ascale              Hscale
              0.0000              0.0000              0.0000
#                  K                   C                   A                   B                   D
            500.0000              0.0000              0.0000              0.0000              0.0000
#   fct_ID         H   fct_ID2   fct_ID3   fct_ID4                      DeltaMin            DeltaMax
         0         1                                                              0.0000              0.0000
#                  F                   E              Ascale              Hscale
              0.0000              0.0000              0.0000
#                  K                   C                   A                   B                   D
           5000.0000              0.0000              0.0000              0.0000              0.0000
#   fct_ID         H   fct_ID2   fct_ID3   fct_ID4                      DeltaMin            DeltaMax
         0         1                                                              0.0000              0.0000
#                  F                   E              Ascale              Hscale
              0.0000              0.0000              0.0000
#                  K                   C                   A                   B                   D
           5000.0000              0.0000              0.0000              0.0000              0.0000
#   fct_ID         H   fct_ID2   fct_ID3   fct_ID4                      DeltaMin            DeltaMax
         0         1                                                              0.0000              0.0000
#                  F                   E              Ascale              Hscale
              0.0000              0.0000              0.0000
#                  K                   C                   A                   B                   D
           5000.0000              0.0000              0.0000              0.0000              0.0000
#   fct_ID         H   fct_ID2   fct_ID3   fct_ID4                      DeltaMin            DeltaMax
         0         1                                                              0.0000              0.0000
#                  F                   E              Ascale              Hscale
              0.0000              0.0000              0.0000
#                 Vo                  Wo                Fcut   Fsmooth

#                 c1                  n1              alpha1               beta1

#                 c2                  n2              alpha2               beta2

#                 c3                  n3              alpha3               beta3

#                 c4                  n4              alpha4               beta4

#                 c5                  n5              alpha5               beta5

#                 c6                  n6              alpha6               beta6

#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
## ROPS 3-Axis Damped Weak Follower Spring (K1=K2=K3=0.01 kN/mm, C1=C2=C3=0.03 kN*ms/mm)
/PROP/SPR_BEAM/16
sprbeam_ROPS_Follower_Damped
#               Mass             Inertia   skew_ID   sens_ID    Isflag     Ifail     Ileng    Ifail2
        1.000000E-04        1.000000E-03
#                 K1                  C1                  A1                  B1                  D1
              0.0100              0.0300
# fct_ID11        H1  fct_ID21  fct_ID31  fct_ID41                     DeltaMin1           DeltaMax1

#                 F1                  E1             Ascale1             Hscale1

#                 K2                  C2                  A2                  B2                  D2
              0.0100              0.0300
# fct_ID12        H2  fct_ID22  fct_ID32  fct_ID42                     DeltaMin2           DeltaMax2

#                 F2                  E2             Ascale2             Hscale2

#                 K3                  C3                  A3                  B3                  D3
              0.0100              0.0300
# fct_ID13        H3  fct_ID23  fct_ID33  fct_ID43                     DeltaMin3           DeltaMax3

#                 F3                  E3             Ascale3             Hscale3

#                 K4                  C4                  A4                  B4                  D4

# fct_ID14        H4  fct_ID24  fct_ID34  fct_ID44                     DeltaMin4           DeltaMax4

#                 F4                  E4             Ascale4             Hscale4

#                 K5                  C5                  A5                  B5                  D5

# fct_ID15        H5  fct_ID25  fct_ID35  fct_ID45                     DeltaMin5           DeltaMax5

#                 F5                  E5             Ascale5             Hscale5

#                 K6                  C6                  A6                  B6                  D6

# fct_ID16        H6  fct_ID26  fct_ID36  fct_ID46                     DeltaMin6           DeltaMax6

#                 F6                  E6             Ascale6             Hscale6

#                 Vo                  Wo                Fcut   Fsmooth

#                 c1                  n1              alpha1               beta1

#                 c2                  n2              alpha2               beta2

#                 c3                  n3              alpha3               beta3

#                 c4                  n4              alpha4               beta4

#                 c5                  n5              alpha5               beta5

#                 c6                  n6              alpha6               beta6

#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
## HEPH Solid Property for pure-Hex8 FOPS hammer (with trailing blank lines for 2026!)
/PROP/SOLID/903
Solid_HEPH_Hammer_903
#   Isolid    Ismstr               Icpre  Itetra10     Inpts   Itetra4    Iframe                  dn
        24         4                   1                                                            
#                 qa                  qb                   h

#         deltaT_min


#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/END
