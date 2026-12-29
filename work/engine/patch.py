from pathlib import Path
import difflib,sys
base=Path("llama.cpp-7635c1fd4/ggml/src")
def edit(rel,changes):
    p=base/rel
    backup=Path("original")/p.name
    backup.parent.mkdir(exist_ok=True)
    if not backup.exists():backup.write_bytes(p.read_bytes())
    orig=s=backup.read_text(encoding="utf8")
    for a,b in changes:
        assert s.count(a)==1,(a,s.count(a))
        s=s.replace(a,b)
    p.write_text(s,encoding="utf8",newline="\n")
    return "".join(difflib.unified_diff(orig.splitlines(True),s.splitlines(True),"a/ggml/src/"+rel,"b/ggml/src/"+rel))
profile=sys.argv[1]=="profile"
fast=sys.argv[1]=="fast"
patch=edit("ggml-backend.cpp",[
("    int prev_backend_id = -1;","""    int prev_backend_id = -1;
    int64_t input_us = 0, cpu_us = 0, enqueue_us = 0;
    int cpu_count = 0;"""),
("        // ensure the previous split's async work", """        const int64_t start_us = ggml_time_us();
        // ensure the previous split's async work"""),
("        if (!sched->callback_eval) {\n            enum ggml_status ec = ggml_backend_graph_compute_async(split_backend, &split->graph);","""        const int64_t t = ggml_time_us();
        input_us += t - start_us;
        if (!sched->callback_eval) {
            enum ggml_status ec = ggml_backend_graph_compute_async(split_backend, &split->graph);
            const int64_t elapsed = ggml_time_us() - t;
            if (ggml_backend_dev_type(ggml_backend_get_device(split_backend)) == GGML_BACKEND_DEVICE_TYPE_CPU) {
                cpu_us += elapsed;
                cpu_count++;
            } else {
                enqueue_us += elapsed;
            }"""),
("        prev_backend_id = split_backend_id;\n    }","""        prev_backend_id = split_backend_id;
    }
    fprintf(stderr, "QPROFILE %d %d %lld %lld %lld\\n", sched->n_splits, cpu_count,
        (long long) input_us, (long long) cpu_us, (long long) enqueue_us);""")
] if profile else [])
changes=[]
if fast:
    changes=[("    if (ith == 0) {\n        // initialize matrix_row_counts", """    // Single-token routed decode: process only active experts. Keep the stock
    // activation conversion and dot product (including reduction order).
    if (ids->type == GGML_TYPE_I32 && ids->ne[1] == 1 && ids->ne[2] == 1 && ids->ne[3] == 1 &&
        n_ids == 8 && n_as == 256 && ne12 == 1 && ne13 == 1 && ne03 == 1 &&
        src1->type == GGML_TYPE_F32 && dst->type == GGML_TYPE_F32 && dst->src[3] == NULL &&
        ((type == GGML_TYPE_IQ4_XS && ne00 == 2048 && ne01 == 512 && ne11 == 1) ||
         (type == GGML_TYPE_Q4_K && ne00 == 512 && ne01 == 2048 && ne11 == 8))) {
        ggml_barrier(params->threadpool);
        const size_t stride = ggml_row_size(vec_dot_type, ne10);
        const ggml_vec_dot_t dot = type_traits_cpu[type].vec_dot;
        const int total = n_ids * (int) ne01;
        int first = (total * ith / nth) & ~15;
        const int last = (total * (ith + 1) / nth) & ~15;
        while (first < last) {
            const int slot = first / ne01;
            const int row = first % ne01;
            const int count = MIN(last - first, ne01 - row);
            const int32_t expert = *(const int32_t *) ((const char *) ids->data + slot * ids->nb[0]);
            GGML_ASSERT(expert >= -1 && expert < n_as);
            float * out = (float *) ((char *) dst->data + slot * nb1) + row;
            if (expert == -1) {
                memset(out, 0, count * sizeof(float));
            } else {
                const char * weights = (const char *) src0->data + expert * nb02 + row * nb01;
                const char * input = (const char *) params->wdata + (slot % ne11) * stride;
                for (int r = 0; r < count; ++r) {
                    dot(ne00, out + r, 0, weights + r * nb01, 0, input, 0, 1);
                }
            }
            first += count;
        }
        return;
    }

    if (ith == 0) {
        // initialize matrix_row_counts""")]
patch+=edit("ggml-cpu/ggml-cpu.c",changes)
Path(sys.argv[1]+".patch").write_text(patch,encoding="utf8",newline="\n")
