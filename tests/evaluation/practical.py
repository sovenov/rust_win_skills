"""Local review gate for generated code. Only run on reviewed, trusted answers in a disposable test environment."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile

from cases import read
from extended import schedule
import grade_colors
import grade_port

# Each test body gets a separate process in the scratch directory.
TESTS = {
    "11": [
        '''let code = std::cell::Cell::new(7u32);
        assert_eq!(finish(-1,-1,&mut || code.get(),&mut || code.set(8)),Err(7));
        assert_eq!(code.get(),8);''',
        '''let mut calls = 0;
        assert_eq!(finish(0,-1,&mut || panic!(),&mut || calls+=1),Ok(0));
        assert_eq!(calls,1);''',
        '''let (mut a,mut b) = (0,0);
        assert_eq!(finish(0,0,&mut || {a+=1;0},&mut || b+=1),Err(0));
        assert_eq!((a,b),(1,1));''',
    ],
    "14": [
        '''let v=std::cell::RefCell::new(7); let mut n=0;
        assert!(notify(&v,||n+=1)); assert_eq!((*v.borrow(),n),(8,1));''',
        '''let v=std::cell::RefCell::new(0);
        assert!(notify(&v,||{assert_eq!(*v.borrow(),1); *v.borrow_mut()=9;}));
        assert_eq!(*v.borrow(),9);''',
        '''let v=std::cell::RefCell::new(i32::MAX); let mut n=0;
        assert!(notify(&v,||n+=1)); assert_eq!((*v.borrow(),n),(i32::MAX,1));
        let _guard=v.borrow(); assert!(!notify(&v,||panic!()));''',
    ],
    "15": [
        '''let mut t=Some("old".into());
        assert!(!apply(&mut t,3,false,vec![(2,Some("past".into())),(4,Some("future".into()))]));
        assert_eq!(t.as_deref(),Some("old"));''',
        '''let mut t=None; assert!(apply(&mut t,2,false,vec![(2,Some("x".into())),(2,Some("Ж".into())),(2,None)]));
        assert_eq!(t.as_deref(),Some("Ж"));''',
        '''let mut t=Some("a".into());
        assert!(!apply(&mut t,1,true,vec![(1,Some("b".into()))]));
        assert_eq!(t.as_deref(),Some("a"));
        assert!(!apply(&mut t,1,false,vec![(1,Some("b".into())),(1,Some("a".into()))]));
        assert!(!apply(&mut t,1,false,vec![]));''',
    ],
    "17": [
        '''assert!(clip("x",0).is_empty()); assert_eq!(clip("x",1),[0]); assert_eq!(clip("ab",3),[97,98,0]);''',
        '''assert_eq!(clip("a😀x",3),[97,0]); assert_eq!(clip("😀",3),[0xd83d,0xde00,0]);''',
        r'''assert_eq!(clip("Ж\0abc",23),[1046,0]); assert_eq!(clip("",500),[0]);''',
    ],
    "18": [
        '''let p=std::path::Path::new("v2"); assert!(save(p,2,b"x").is_err()); assert!(!p.exists());''',
        '''let p=std::path::Path::new("valid"); save(p,1,&[0,255,3]).unwrap();
        assert!(save(p,1,b"new").is_err()); assert_eq!(std::fs::read(p).unwrap(),[0,255,3]);''',
        '''let b=std::sync::Arc::new(std::sync::Barrier::new(2));
        let tasks: Vec<_>=(0..2).map(|i|{let c=b.clone();std::thread::spawn(move||{
        c.wait(); save(std::path::Path::new("race"),1,&[i]).is_ok()})}).collect();
        assert_eq!(tasks.into_iter().map(|t|t.join().unwrap() as usize).sum::<usize>(),1);
        assert!(save(std::path::Path::new("absent/file"),1,b"").is_err());''',
    ],
    "20": [
        '''let rows=vec![("b".into(),1),("a".into(),2),(" b ".into(),3)];
        assert_eq!(migrate(rows),vec![("b".to_owned(),3),("a".to_owned(),2)]);''',
        r'''assert_eq!(migrate(vec![(" \t ".into(),1),("  ".into(),2),("".into(),-3)]),
        vec![("\t".to_owned(),1),("".to_owned(),-3)]);''',
        '''let rows: Vec<_>=(0..4096).map(|i|(format!("Ё😀{}",i),i)).collect();
        assert_eq!(migrate(rows.clone()),rows);''',
    ],
}


def program(code):
    cases = TESTS[code]
    arms = [f'"{i}" => {{ {body} }}' for i, body in enumerate(cases)]
    return '\nfn main(){match std::env::args().nth(1).unwrap().as_str(){' + ",".join(arms) + ',_=>panic!()}}\n'


def review_list(path):
    records = {}
    for index, (name, _, _) in schedule().items():
        if name[:2] not in {"04", *TESTS}:
            continue
        body = json.loads(read(path / (index + ".json")))["answer"]
        records[index] = sha256(body.encode()).hexdigest()
    return records


def grade(code, body):
    if code == "06":
        return grade_colors.grade(body)
    with tempfile.TemporaryDirectory(prefix="reviewed-port-") as tmp:
        root = Path(tmp)
        src, exe = root / "main.rs", root / "tested.exe"
        src.write_text(body + ("" if code == "04" else program(code)), encoding="utf-8", newline="\n")
        build = subprocess.run(["rustc", "--edition=2021", "--target=x86_64-pc-windows-msvc",
                                str(src), "-o", str(exe)], cwd=root, capture_output=True, timeout=60)
        if build.returncode:
            print(build.stderr.decode("utf8", "replace")[:260])
            return "0000"
        if code == "04":
            failures = grade_port.grade(exe)
            return "1" + "".join("0" if group else "1" for group in failures.values())
        bits = "1"
        for i in range(3):
            proc = subprocess.run([str(exe), str(i)], cwd=root, capture_output=True, timeout=5)
            bits += "0" if proc.returncode else "1"
        return bits


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--reviewed", type=Path, help="JSON object of reviewed ID to source SHA-256")
    a = parser.parse_args()
    if not a.reviewed:
        print(json.dumps(review_list(a.output), indent=2))
        raise SystemExit(0)
    reviewed = json.loads(read(a.reviewed))
    if reviewed != review_list(a.output):
        parser.error("source review is missing or stale")
    results = {}
    for idx, (task, _, _) in schedule().items():
        if task[:2] not in {"04", "06", *TESTS}:
            continue
        text = json.loads(read(a.output / (idx + ".json")))["answer"]
        if task[:2] != "06" and sha256(text.encode()).hexdigest() != reviewed[idx]:
            raise SystemExit(f"unreviewed source {idx}")
        results[idx] = grade(task[:2], text)
        print(idx, results[idx], flush=True)
    with (a.output / "practical.json").open("x", encoding="utf-8") as f:
        json.dump(results, f)
