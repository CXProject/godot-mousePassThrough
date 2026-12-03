"""Summarize quantiles from raw core, scaling and desktop CSVs."""
import csv
import math
from pathlib import Path
from statistics import mean, median
import sys


def rows(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def quant(values, p):
    a=sorted(values)
    return a[math.ceil(p*len(a))-1]


def core(folder, out):
    writer=csv.writer(out)
    writer.writerow(["load","round","version","p50_us","p95_us","p99_us","query_p95_us","sync_p95_us","bytes_per_step","hit_rate","errors","p95_candidate_over_baseline"])
    for load in ("small","dynamic","dense","sparse"):
        for r in range(1,8):
            base=None
            for version in ("baseline","candidate"):
                a=rows(folder/f"{r}-{version}-{load}.csv")
                assert len(a)>=5000
                def us(key,p):
                    return round(quant([int(x[key])*1e6/int(x["frequency"]) for x in a],p),3)
                p95=us("full",.95)
                if base is None: base=p95
                writer.writerow([load,r,version,us("full",.50),p95,us("full",.99),us("query",.95),us("sync",.95),
                    mean(int(x["bytes"]) for x in a),mean(x["expected"]=="True" for x in a),
                    sum(x["actual"]!=x["expected"] for x in a),round(p95/base,4) if version=="candidate" else ""])


def scale(folder,out):
    writer=csv.writer(out)
    writer.writerow(["layout","p95_us","bytes_per_step","max_samples","queries_per_step_by_window","style_reads_per_step",
                     "style_writes_per_step","cpu_cores","gpu_p95_ms","median_working_set_mib"])
    for path in sorted(folder.glob("*.csv")):
        if path.name.endswith(".frames.csv"): continue
        a=rows(path)
        frames=rows(path.with_suffix(".frames.csv"))
        def average(key): return round(mean(int(x[key]) for x in a),3)
        writer.writerow([path.stem,quant([int(x["ticks"])*1e6/int(x["freq"]) for x in a],.95),average("bytes"),
            max(int(x["samples"]) for x in a)," ".join(str(average("q"+str(i))) for i in range(int(path.name[0]))),
            average("reads"),average("writes"),round(float(frames[0]["cpu_cores"]),3),
            round(quant([float(x["gpu_ms"]) for x in frames],.95),4),round(median(int(x["working_set_bytes"]) for x in frames)/2**20,2)])


def desktop(folder,out):
    writer=csv.writer(out)
    writer.writerow(["configuration","case","interval_ms","trials","first_correct","both_correct","lost","extra","style_p95_ms","observed_styles"])
    groups={}
    for path in sorted(folder.glob("*.csv")):
        for x in rows(path):
            config=path.stem.lstrip("0123456789-")
            groups.setdefault((config,x["case"],x["interval_ms"]),[]).append(x)
    for key,a in sorted(groups.items()):
        delays=[int(x["style_delay_us"])/1000 for x in a if x["style_delay_us"] and int(x["pre_release_exstyle"])!=0]
        writer.writerow([*key,len(a),sum(x["received"].split(" ")[0]==x["expected"]+"/down" for x in a),
            sum(x["correct"]=="True" for x in a),sum(int(x["lost"]) for x in a),sum(int(x["extra"]) for x in a),
            round(quant(delays,.95),3) if delays else "",len(delays)])


if __name__=="__main__":
    summarize={"core":core,"scale":scale,"desktop":desktop}[sys.argv[1]]
    if len(sys.argv)>3:
        with open(sys.argv[3],"w",newline="") as out:
            summarize(Path(sys.argv[2]),out)
    else:
        summarize(Path(sys.argv[2]),sys.stdout)
