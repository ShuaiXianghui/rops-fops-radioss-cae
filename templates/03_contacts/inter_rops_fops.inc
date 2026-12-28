#RADIOSS STARTER
##==============================================================================
## Verified Contact Templates for ROPS & FOPS (Exact 100-Column Layout)
## Replace placeholder SET IDs (9001..9012) with pure /SET/GENERAL IDs in your model.
##==============================================================================
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
## 1a) 1D Seam-Weld Springs (/INTER/TYPE2, Spotflag=27, Ignore=1, dsearch=10.0 cols 81-100)
/INTER/TYPE2/1
SeamWeld_1DSpring_Spot27
# grnod_id   surf_id    Ignore  Spotflag     Level   Isearch     Idel2                       dsearch
      9001      9002         1        27         0         0         0                       10.0000

#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
## 1b) Direct Shell-Edge-to-Shell-Face Tie ONLY (no 1D spring): Spotflag=25
/INTER/TYPE2/2
DirectShellTie_Spot25
# grnod_id   surf_id    Ignore  Spotflag     Level   Isearch     Idel2                       dsearch
      9003      9004         1        25         0         0         0                       10.0000
#       Fscale_stiff
              1.0000
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
## 2) ROPS Side Plate Contact (/INTER/TYPE7, sens_ID=4, Fpenmax=0.80)
## CRITICAL: Card 3 dtmin occupies 20 columns (cols 61-80) before Irem_gap (cols 81-90)!
/INTER/TYPE7/199
side1
#  Slav_id   Mast_id      Istf      Ithe      Igap                Ibag      Idel     Icurv      Iadm
      9005      9006         4         0         2                   0         1                    
#          Fscalegap             GAP_MAX             Fpenmax
              0.8000                                  0.8000
#              Stmin               Stmax          %mesh_size               dtmin  Irem_gap   Irem_i2
              1.0000                                                                     0          
#              Stfac                Fric              Gapmin              Tstart               Tstop
              1.0000              0.1000              0.5000                                        
#      IBC                        Inacti                VisS                VisF              Bumult
       000                             6                                                            
#    Ifric    Ifiltr               Xfreq     Iform   sens_ID   fct_IDF            Ascale_F   fric_ID
         0         0                                       2         4                              
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
## 3) FOPS Hammer-to-Upper-Cab Contact (/INTER/TYPE7, Gapmin=1.0, Idel=2, Irem_gap=2)
/INTER/TYPE7/260
TYPE7_FOPS_Hammer_to_Cab
#  Slav_id   Mast_id      Istf      Ithe      Igap                Ibag      Idel     Icurv      Iadm
      9007      9008         4         0         2                   0         2                    
#          Fscalegap             GAP_MAX             Fpenmax
              0.8000                                        
#              Stmin               Stmax          %mesh_size               dtmin  Irem_gap   Irem_i2
              1.0000                                                                     2          
#              Stfac                Fric              Gapmin              Tstart               Tstop
              1.0000              0.1500              1.0000                                        
#      IBC                        Inacti                VisS                VisF              Bumult
       000                             6                                                            
#    Ifric    Ifiltr               Xfreq     Iform   sens_ID   fct_IDF            Ascale_F   fric_ID
         0         0                                       2                                        
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
## 4) Cab Self-Contact (/INTER/TYPE7, distinct slave/master /SET/GENERAL IDs!)
/INTER/TYPE7/250
TYPE7_Cab_Self_Contact
#  Slav_id   Mast_id      Istf      Ithe      Igap                Ibag      Idel     Icurv      Iadm
      9009      9010         4         0         2                   0         2                    
#          Fscalegap             GAP_MAX             Fpenmax
              0.8000                                        
#              Stmin               Stmax          %mesh_size               dtmin  Irem_gap   Irem_i2
              1.0000                                                                     2          
#              Stfac                Fric              Gapmin              Tstart               Tstop
              1.0000              0.1500              0.5000                                        
#      IBC                        Inacti                VisS                VisF              Bumult
       000                             6                                                            
#    Ifric    Ifiltr               Xfreq     Iform   sens_ID   fct_IDF            Ascale_F   fric_ID
         0         0                                       2                                        
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
