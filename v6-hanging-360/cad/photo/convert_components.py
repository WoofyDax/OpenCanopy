"""Turns the KiCad STEP models into meshes with their real colours.   python convert_components.py ASSETS   (needs cadquery)"""
import sys,os,glob,numpy as np
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ColorType
from OCP.TDF import TDF_LabelSequence
from OCP.Quantity import Quantity_Color
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE, TopAbs_SOLID, TopAbs_REVERSED, TopAbs_SHELL
from OCP.TopoDS import TopoDS
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRep import BRep_Tool
from OCP.TopLoc import TopLoc_Location
def conv(f,out):
    doc=TDocStd_Document(TCollection_ExtendedString("x")); rd=STEPCAFControl_Reader(); rd.SetColorMode(True); rd.ReadFile(f); rd.Transfer(doc)
    st=XCAFDoc_DocumentTool.ShapeTool_s(doc.Main()); ct=XCAFDoc_DocumentTool.ColorTool_s(doc.Main()); ls=TDF_LabelSequence(); st.GetFreeShapes(ls)
    V,F,C,cols=[],[],[],{}
    def col(sh):
        c=Quantity_Color()
        for t in (XCAFDoc_ColorType.XCAFDoc_ColorSurf,XCAFDoc_ColorType.XCAFDoc_ColorGen):
            if ct.GetColor(sh,t,c): return (round(c.Red(),4),round(c.Green(),4),round(c.Blue(),4))
        return None
    n=0
    for i in range(1,ls.Length()+1):
        sh=st.GetShape_s(ls.Value(i)); BRepMesh_IncrementalMesh(sh,.012,False,.22,True); top=col(sh)
        def faces(q,c0):
            nonlocal n
            e=TopExp_Explorer(q,TopAbs_FACE)
            while e.More():
                fc=TopoDS.Face_s(e.Current()); c=col(fc) or c0 or (.5,.5,.5); loc=TopLoc_Location(); T=BRep_Tool.Triangulation_s(fc,loc)
                if T:
                    tr=loc.Transformation(); vs=[T.Node(k).Transformed(tr) for k in range(1,T.NbNodes()+1)]; V.extend((p.X(),p.Y(),p.Z()) for p in vs); ci=cols.setdefault(c,len(cols))
                    for k in range(1,T.NbTriangles()+1):
                        a,b,d=T.Triangle(k).Get()
                        if fc.Orientation()==TopAbs_REVERSED: a,b=b,a
                        F.append((n+a-1,n+b-1,n+d-1)); C.append(ci)
                    n+=len(vs)
                e.Next()
        e=TopExp_Explorer(sh,TopAbs_SOLID); k=0
        while e.More(): faces(e.Current(),col(e.Current()) or top); e.Next(); k+=1
        if not k: faces(sh,top)
    V=np.array(V); np.savez(out,V=V,F=np.array(F),C=np.array(C),cols=np.array(list(cols))); print(os.path.basename(f),len(F),'tris bbox',V.min(0).round(2),V.max(0).round(2),[tuple(round(float(x),2) for x in c) for c in cols],flush=True)
A = sys.argv[1]; os.makedirs(os.path.join(A, 'comp'), exist_ok=True)
for f in sorted(glob.glob(os.path.join(A, 'step', '*.step'))):
    try: conv(f, os.path.join(A, 'comp', os.path.basename(f)[:-5] + '.npz'))
    except Exception as e: print('ERR',f,e)
