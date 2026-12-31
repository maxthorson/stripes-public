// Export simple linear hair, with explicit per-point diameters and linear color.
// UE 5.9 rejected the knot counts in Blender's native Alembic hair export.
#include <Alembic/AbcCoreOgawa/All.h>
#include <Alembic/AbcGeom/All.h>
#include <fstream>
#include <vector>
using namespace Alembic::AbcGeom;
int main(int argc, char** argv) {
    if (argc != 3) return 1;
    std::ifstream src(argv[1],std::ios::binary);
    int32_t n, k;
    auto read = [&](auto& data) {
        src.read(reinterpret_cast<char*>(data.data()), data.size()*sizeof(data[0]));
    };
    src.read(reinterpret_cast<char*>(&n),4);
    src.read(reinterpret_cast<char*>(&k),4);
    if (!src || n<=0 || n>4000000 || k<2 || k>64) return 2;
    std::vector<int32_t> counts(n,k);
    std::vector<V3f> points(n*k);
    std::vector<float> widths(n*k);
    std::vector<C3f> color(n*k);
    read(points);
    read(widths);
    read(color);
    if (!src || src.peek()!=EOF) return 3;
    OArchive abc(Alembic::AbcCoreOgawa::WriteArchive(),argv[2]);
    OCurves obj(abc.getTop(),"Strands");
    auto& schema = obj.getSchema();
    schema.set(OCurvesSchema::Sample(P3fArraySample(points),Int32ArraySample(counts),
        kLinear,kNonPeriodic,OFloatGeomParam::Sample(FloatArraySample(widths),kVertexScope)));
    OC3fGeomParam pigment(schema.getArbGeomParams(),"groom_color",false,kVertexScope,1);
    pigment.set(OC3fGeomParam::Sample(C3fArraySample(color),kVertexScope));
}
