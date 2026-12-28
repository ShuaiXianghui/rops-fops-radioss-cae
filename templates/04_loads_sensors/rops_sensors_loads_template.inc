#RADIOSS STARTER
##==============================================================================
## ROPS 4-Sensor Dual-Criterion Stop Chain & Loading Template (M = 13,700 kg)
## Pure /SET/GENERAL | GB/T 17922-2014 / ISO 3471:2008 wheeled_earthmoving
## Regenerate automatically for other machine masses via tools/gen_rops_fops_deck.py
##==============================================================================
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/SET/GENERAL/501
#title
ROPS_Side_Master                                                                                    
#KEY             ID1       ID2       ID3       ID4       ID5       ID6       ID7       ID8       ID9
NODE          480832
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/SET/GENERAL/502
#title
ROPS_Top_Master                                                                                     
#KEY             ID1       ID2       ID3       ID4       ID5       ID6       ID7       ID8       ID9
NODE          480833
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/SET/GENERAL/503
#title
ROPS_Long_Master                                                                                    
#KEY             ID1       ID2       ID3       ID4       ID5       ID6       ID7       ID8       ID9
NODE          480834
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/SENSOR/RBODY/1
ROPS_Side_Force_Sens
#             Tdelay
                 0.0
# rbody_ID       DIR                Fmin                Fmax                Tmin
    416640        TF                                  87.542                1.00
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/SENSOR/WORK/2
ROPS_Side_Work_Sens
#             Tdelay
                 0.0
# node_ID1  node_ID2                Wmax                Tmin
    480832                      18527.24                1.00
#  sect_ID    int_ID  rbody_ID  rwall_ID
                        416640
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/SENSOR/AND/3
ROPS_Side_AND
#             Tdelay
                 0.0
# sens_ID1  sens_ID2
         2         1
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/SENSOR/NOT/4
ROPS_Side_NOT_StopContact
#             Tdelay
                 0.0
# sens_ID1
         3
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/BCS/10
ROPS_Side_Guide_BC
#  Tra rot   skew_ID  grnod_ID
   110 111         0       501
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/FUNCT_SMOOTH/10
ROPS_Side_Disp_Curve
#           Ascale_x            Fscale_y            Ashift_x            Fshift_y

#                  X                   Y
                 0.0                 0.0
                 1.0                 0.0
               215.0               320.0
               260.0                 0.0
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/FUNCT_SMOOTH/11
ROPS_Top_Force_Curve
#           Ascale_x            Fscale_y            Ashift_x            Fshift_y

#                  X                   Y
                 0.0                 0.0
               295.0                 0.0
               395.0             268.657
               420.0             268.657
               445.0                 0.0
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/FUNCT_SMOOTH/12
ROPS_Long_Force_Curve
#           Ascale_x            Fscale_y            Ashift_x            Fshift_y

#                  X                   Y
                 0.0                 0.0
               470.0                 0.0
               540.0              70.034
               555.0              70.034
               570.0                 0.0
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/IMPDISP/1
ROPS_Side_ImpDisp
#   Ifunct       DIR     Iskew   Isensor   Gnod_id     Frame     Icoor
        10         Z         0         0       501                   0
#            Scale_x             Scale_y              Tstart               Tstop
                                   -1.00                 0.0
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/CLOAD/1
ROPS_Top_Cload
#funct_IDT       Dir   skew_ID sensor_ID  grnod_ID                       Ascalex             Fscaley
        11         Y         0         0       502                                             -1.00
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/CLOAD/2
ROPS_Long_Cload
#funct_IDT       Dir   skew_ID sensor_ID  grnod_ID                       Ascalex             Fscaley
        12         X         0         0       503                                             -1.00
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/TH/NODE/20
TH_ROPS_Plate_Masters
#  var_ID1   var_ID2   var_ID3   var_ID4   var_ID5   var_ID6   var_ID7   var_ID8   var_ID9  var_ID10
DEF
#  node_ID   skew_ID                                         node_name
    480832         0Side_Master
    480833         0Top_Master
    480834         0Long_Master
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
/TH/INTER/21
TH_ROPS_Contacts
#  var_ID1   var_ID2   var_ID3   var_ID4   var_ID5   var_ID6   var_ID7   var_ID8   var_ID9  var_ID10
DEF
#  Obj_ID1   Obj_ID2   Obj_ID3
       199       200       201
#---1----|----2----|----3----|----4----|----5----|----6----|----7----|----8----|----9----|---10----|
