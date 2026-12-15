# -*- python -*-

# This software was produced by NIST, an agency of the U.S. government,
# and by statute is not subject to copyright in the United States.
# Recipients of this software assume all responsibilities associated
# with its operation, modification and maintenance. However, to
# facilitate maintenance we ask that before distributing modified
# versions of this software, you first contact the authors at
# oof_manager@nist.gov. 

import unittest, os
from . import memorycheck
from .UTILS import file_utils
#file_utils.generate = True


class OOF_PyProperties(unittest.TestCase):
    def setUp(self):
        global outputdestination
        from ooflib.engine.IO import outputdestination
        OOF.Microstructure.New(
            name='microstructure',
            width=1.0, height=1.0,
            width_in_pixels=10, height_in_pixels=10)
        OOF.Material.New(
            name='material', material_type='bulk')
        OOF.Material.Assign(
            material='material',
            microstructure='microstructure',
            pixels=every)
        OOF.Skeleton.New(
            name='skeleton',
            microstructure='microstructure',
            x_elements=10, y_elements=10,
            skeleton_geometry=QuadSkeleton(
                left_right_periodicity=False,top_bottom_periodicity=False))
        OOF.Mesh.New(
            name='mesh',
            skeleton='microstructure:skeleton',
            element_types=['D2_2', 'T3_3', 'Q4_4'])
                  
        OOF.Subproblem.Set_Solver(
            subproblem='microstructure:skeleton:mesh:default',
            solver_mode=BasicSolverMode(
                time_stepper=BasicStaticDriver(),
                matrix_method=BasicIterative(
                    tolerance=1e-13,max_iterations=1000)))

    def tearDown(self):
        OOF.Material.Delete(name='material')

    #=--=##=--=##=--=##=--=##=--=##=--=##=--=##=--=#

    @memorycheck.check('microstructure')
    def HeatConductivity(self):
        OOF.Material.Add_property(
            name='material',
            property='Thermal:Conductivity:PyIsotropic')
        OOF.Material.Add_property(
            name="material",
            property='HeatCondValue')
        OOF.Subproblem.Field.Define(
            subproblem='microstructure:skeleton:mesh:default',
            field=Temperature)
        OOF.Subproblem.Field.Activate(
            subproblem='microstructure:skeleton:mesh:default',
            field=Temperature)
        OOF.Mesh.Field.In_Plane(
            mesh='microstructure:skeleton:mesh',
            field=Temperature)
        OOF.Subproblem.Equation.Activate(
            subproblem='microstructure:skeleton:mesh:default',
            equation=Heat_Eqn)
        OOF.Mesh.Boundary_Conditions.New(
            name='bc',
            mesh='microstructure:skeleton:mesh',
            condition=DirichletBC(
                field=Temperature,field_component='',
                equation=Heat_Eqn,eqn_component='',
                profile=ConstantProfile(value=0.0),
                boundary='top'))
        OOF.Mesh.Boundary_Conditions.New(
            name='bc<2>', 
            mesh='microstructure:skeleton:mesh',
            condition=DirichletBC(
                field=Temperature,field_component='',
                equation=Heat_Eqn,eqn_component='',
                profile=ConstantProfile(value=1),
                boundary='bottomleft'))
        OOF.Subproblem.Set_Solver(
            subproblem='microstructure:skeleton:mesh:default',
            solver_mode=BasicSolverMode(
                time_stepper=BasicStaticDriver(),
                matrix_method=BasicIterative(
                    tolerance=1e-13,max_iterations=1000)))
        OOF.Mesh.Set_Field_Initializer(
            mesh='microstructure:skeleton:mesh',
            field=Temperature, initializer=ConstScalarFieldInit(value=0.0))
        self.heatCondTest()

        # Repeat the calculation with the C++ Heat Conductivity Property.
        OOF.Material.Remove_property(
            name='material',
            property='Thermal:Conductivity:PyIsotropic')
        OOF.Property.Copy(
            property="Thermal:Conductivity:Isotropic",
            new_name="instance")
        OOF.Property.Parametrize.Thermal.Conductivity.Isotropic.instance(
            kappa=1.0)
        OOF.Material.Add_property(
            name='material',
            property='Thermal:Conductivity:Isotropic:instance')
        self.heatCondTest()
        OOF.Property.Delete(property="Thermal:Conductivity:Isotropic:instance")

    def heatCondTest(self):
        OOF.Mesh.Apply_Field_Initializers(
            mesh='microstructure:skeleton:mesh')
        OOF.Mesh.Solve(mesh='microstructure:skeleton:mesh', endtime=0.0)
        OOF.Mesh.Analyze.Direct_Output(
            mesh='microstructure:skeleton:mesh',
            time=latest, 
            data=getOutput('Field:Value',field=Temperature),
            domain=EntireMesh(),
            sampling=GridSampleSet(
                x_points=10,y_points=10,show_x=True,show_y=True),
            destination=OutputStream(filename='pyprop.out',mode='w'))
        outputdestination.forgetTextOutputStreams()
        self.assertTrue(file_utils.fp_file_compare(
                'pyprop.out',
                os.path.join('mesh_data', 'pyheatcond.out'),
                1.e-6))
        file_utils.remove('pyprop.out')

    #=--=##=--=##=--=##=--=##=--=##=--=##=--=##=--=#

    @memorycheck.check('microstructure')
    def Elasticity(self):
        # PyIsotropic elasticity has a settable parameter.  Set it to
        # a non-default value to test that it can be set.
        cijkl = IsotropicRank4TensorEnu(young=1,poisson=0.1)
        OOF.Property.Copy(
            property='Mechanical:Elasticity:PyIsotropic', new_name='instance')
        OOF.Property.Parametrize.Mechanical.Elasticity.PyIsotropic.instance(
            cijkl=cijkl)
        OOF.Material.Add_Property(
            name='material',
            property='Mechanical:Elasticity:PyIsotropic:instance')
        
        OOF.Subproblem.Field.Define(
            subproblem='microstructure:skeleton:mesh:default',
            field=Displacement)
        OOF.Subproblem.Field.Activate(
            subproblem='microstructure:skeleton:mesh:default',
            field=Displacement)
        OOF.Mesh.Field.In_Plane(
            mesh='microstructure:skeleton:mesh',
            field=Displacement)
        OOF.Subproblem.Equation.Activate(
            subproblem='microstructure:skeleton:mesh:default',
            equation=Force_Balance)
        OOF.Mesh.Boundary_Conditions.New(
            name='bc',
            mesh='microstructure:skeleton:mesh',
            condition=DirichletBC(
                field=Displacement,field_component='y',
                equation=Force_Balance,eqn_component='y',
                profile=ConstantProfile(value=0.1),
                boundary='top'))
        OOF.Mesh.Boundary_Conditions.New(
            name='bc<2>', 
            mesh='microstructure:skeleton:mesh',
            condition=DirichletBC(
                field=Displacement,field_component='y',
                equation=Force_Balance,eqn_component='y',
                profile=ConstantProfile(value=0),
                boundary='bottom'))
        OOF.Mesh.Boundary_Conditions.New(
            name='bc<3>', 
            mesh='microstructure:skeleton:mesh',
            condition=DirichletBC(
                field=Displacement,field_component='x',
                equation=Force_Balance,eqn_component='x',
                profile=ConstantProfile(value=0),
                boundary='bottom'))
        OOF.Mesh.Set_Field_Initializer(
            mesh='microstructure:skeleton:mesh',
            field=Displacement,
            initializer=ConstTwoVectorFieldInit(cx=0.0,cy=0.0))
        self.elasticityTest()
        # Clean up
        OOF.Material.Remove_property(
            name='material', 
            property='Mechanical:Elasticity:PyIsotropic')
        OOF.Property.Delete(
            property='Mechanical:Elasticity:PyIsotropic:instance')

        # Do the same calculation with the equivalent C++ Property.
        OOF.Property.Copy(
            property='Mechanical:Elasticity:Isotropic', new_name='instance')
        OOF.Property.Parametrize.Mechanical.Elasticity.Isotropic.instance(
            cijkl=cijkl)
        OOF.Material.Add_Property(
            name='material',
            property='Mechanical:Elasticity:Isotropic:instance')
        self.elasticityTest()
        # Clean up
        OOF.Property.Delete(
            property='Mechanical:Elasticity:Isotropic:instance')

    def elasticityTest(self):
        OOF.Mesh.Apply_Field_Initializers(
            mesh='microstructure:skeleton:mesh')
        OOF.Mesh.Solve(mesh='microstructure:skeleton:mesh', endtime=0.0)
        OOF.Mesh.Analyze.Direct_Output(
            mesh='microstructure:skeleton:mesh',
            time=latest, 
            data=getOutput('Field:Value',field=Displacement),
            domain=EntireMesh(),
            sampling=GridSampleSet(
                x_points=10,y_points=10,show_x=True,show_y=True),
            destination=OutputStream(filename='pyprop.out',mode='w'))
        outputdestination.forgetTextOutputStreams()
        self.assertTrue(file_utils.fp_file_compare(
                'pyprop.out',
                os.path.join('mesh_data', 'pyelasticity.out'),
                1.e-6))
        file_utils.remove('pyprop.out')

    #=--=##=--=##=--=##=--=##=--=##=--=##=--=##=--=#

    @memorycheck.check('microstructure')
    def StressFreeStrain(self):
        OOF.Material.Add_property(
            name='material', 
            property='Mechanical:StressFreeStrain:PyIsotropic')
        OOF.Material.Add_property(
            name='material', 
            property='Mechanical:Elasticity:Isotropic')
        OOF.Subproblem.Field.Define(
            subproblem='microstructure:skeleton:mesh:default',
            field=Displacement)
        OOF.Subproblem.Field.Activate(
            subproblem='microstructure:skeleton:mesh:default',
            field=Displacement)
        OOF.Mesh.Field.In_Plane(
            mesh='microstructure:skeleton:mesh',
            field=Displacement)
        OOF.Subproblem.Equation.Activate(
            subproblem='microstructure:skeleton:mesh:default',
            equation=Force_Balance)
        OOF.Mesh.Boundary_Conditions.New(
            name='bc',
            mesh='microstructure:skeleton:mesh',
            condition=DirichletBC(
                field=Displacement,field_component='x',
                equation=Force_Balance,eqn_component='x',
                profile=ConstantProfile(value=0.0),
                boundary='bottom'))
        OOF.Mesh.Boundary_Conditions.New(
            name='bc<2>',
            mesh='microstructure:skeleton:mesh', 
            condition=DirichletBC(
                field=Displacement,field_component='y',
                equation=Force_Balance,eqn_component='y',
                profile=ConstantProfile(value=0.0),
                boundary='bottom'))
        OOF.Mesh.Set_Field_Initializer(
            mesh='microstructure:skeleton:mesh', 
            field=Displacement,
            initializer=ConstTwoVectorFieldInit(cx=0.0,cy=0.0))
        self.stressFreeStrainTest()

        # Compare to the C++ StressFreeStrain Property
        OOF.Material.Remove_property(
            name='material', 
            property='Mechanical:StressFreeStrain:PyIsotropic')
        OOF.Property.Copy(
            property='Mechanical:StressFreeStrain:Isotropic',
            new_name='instance')
        OOF.Property.Parametrize.Mechanical.StressFreeStrain.Isotropic.instance(
            epsilon0=0.1)
        OOF.Material.Add_property(
            name='material', 
            property='Mechanical:StressFreeStrain:Isotropic:instance')
        self.stressFreeStrainTest()
        
        OOF.Property.Delete(
            property='Mechanical:StressFreeStrain:Isotropic:instance')

    def stressFreeStrainTest(self):
        OOF.Mesh.Apply_Field_Initializers(
            mesh='microstructure:skeleton:mesh')
        OOF.Mesh.Solve(mesh='microstructure:skeleton:mesh', endtime=0.0)
        OOF.Mesh.Analyze.Direct_Output(
            mesh='microstructure:skeleton:mesh',
            time=latest, 
            data=getOutput('Field:Value',field=Displacement),
            domain=EntireMesh(),
            sampling=GridSampleSet(
                x_points=10,y_points=10,show_x=True,show_y=True),
            destination=OutputStream(filename='pyprop.out',mode='w'))
        outputdestination.forgetTextOutputStreams()
        self.assertTrue(file_utils.fp_file_compare(
                'pyprop.out',
                os.path.join('mesh_data', 'pystressfreestrain.out'),
                1.e-6))
        file_utils.remove('pyprop.out')


#=--=##=--=##=--=##=--=##=--=##=--=##=--=##=--=##=--=##=--=##=--=#

test_set = [
    OOF_PyProperties("HeatConductivity"),
    OOF_PyProperties("Elasticity"),
    OOF_PyProperties("StressFreeStrain")
]
