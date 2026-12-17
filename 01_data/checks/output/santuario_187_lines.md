# SANTUARIO-187: hand-labelled bug-fix lines per production file

Project `santuario-java`. Issue SANTUARIO-187: "Reusing XMLSignature for signing and verifying fails on same thread" (type `Bug`, verified type `bug`).

Bug-fix lines are exactly `hunk.lines_verified["bugfix"]`. Line numbers: `old N` = line N of the file before the commit (removed line), `new N` = line N after it (added line). Line kinds: **pkg/import** = `package`/`import` statement; **code** = any other non-blank, non-comment line; **blank** and **comment** are shown separately.

## Commit `1a1ff9e07af71b6bcb0ecdf726a3fff7ce2b5ae9`

- Date: 2011-11-03 14:34:57 (UTC); parents: 1; validated_bugfix: True
- Message: [SANTUARIO-187] - Rename org.jcp package in the 1.5 release
- Prediction dates whose 6-month label window contains it: 2011-07-01

101 file changes in total: 45 production .java files; not production: 2 non-.java, 54 excluded .java (test/example/...).

| Category | Production files |
|---|---|
| REAL CODE | 1 |
| PACKAGE/IMPORT + BLANK/COMMENT ONLY | 0 |
| ONLY PACKAGE/IMPORT | 44 |
| NO BUG-FIX LINES | 0 |
| **Total** | **45** |

### Overview

Built rows: the file's row on each date above in `data/processed` (by the file id it had then, matched by its path before the commit), as label / label_clean → label_clean in the rule-2 test build.

| # | Category | File (after the commit) | Mode | Bug-fix lines: pkg/import · code · blank · comment | Built rows |
|---|---|---|---|---|---|
| 1 | REAL CODE | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/XMLDSigRI.java` | R | 2 · 27 · 0 · 0 | 2011-07-01: 1/1 → 1 |
| 2 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/DigesterOutputStream.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 3 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/MacOutputStream.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 4 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/SignerOutputStream.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 5 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/AbstractDOMSignatureMethod.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 6 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/ApacheCanonicalizer.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 7 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/ApacheData.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 8 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/ApacheNodeSetData.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 9 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/ApacheOctetStreamData.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 10 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/ApacheTransform.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 11 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMBase64Transform.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 12 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMCanonicalXMLC14N11Method.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 13 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMCanonicalXMLC14NMethod.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 14 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMCanonicalizationMethod.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 15 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMCryptoBinary.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 16 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMDigestMethod.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 17 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMEnvelopedTransform.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 18 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMExcC14NMethod.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 19 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMHMACSignatureMethod.java` | R | 4 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 20 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMKeyInfo.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 21 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMKeyInfoFactory.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 22 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMKeyName.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 23 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMKeyValue.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 24 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMManifest.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 25 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMPGPData.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 26 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMReference.java` | R | 4 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 27 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMRetrievalMethod.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 28 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMSignatureMethod.java` | R | 4 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 29 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMSignatureProperties.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 30 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMSignatureProperty.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 31 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMSignedInfo.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 32 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMStructure.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 33 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMSubTreeData.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 34 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMTransform.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 35 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMURIDereferencer.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 36 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMUtils.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 37 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMX509Data.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 38 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMX509IssuerSerial.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 39 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMXMLObject.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/1 → 1 |
| 40 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMXMLSignature.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 41 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMXMLSignatureFactory.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/1 → 1 |
| 42 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMXPathFilter2Transform.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 43 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMXPathTransform.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 44 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMXSLTTransform.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |
| 45 | ONLY PACKAGE/IMPORT | `src/main/java/org/apache/jcp/xml/dsig/internal/dom/Utils.java` | R | 2 · 0 · 0 · 0 | 2011-07-01: 1/0 → 0 |

### Per file: every hand-labelled bug-fix line

#### 1. REAL CODE: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/XMLDSigRI.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/XMLDSigRI.java`
- Hunks: 14 (14 with hand-validated labels); bug-fix lines: 29

```text
[pkg/import] hunk  1  old 32    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 32    +package org.apache.jcp.xml.dsig.internal.dom;
[code      ] hunk  2  old 60    -        super("XMLDSig", 1.50, INFO);
[code      ] hunk  3  old 64    -                "org.jcp.xml.dsig.internal.dom.DOMXMLSignatureFactory");
[code      ] hunk  3  new 64    +                "org.apache.jcp.xml.dsig.internal.dom.DOMXMLSignatureFactory");
[code      ] hunk  3  old 66    -                "org.jcp.xml.dsig.internal.dom.DOMKeyInfoFactory");
[code      ] hunk  3  new 66    +                "org.apache.jcp.xml.dsig.internal.dom.DOMKeyInfoFactory");
[code      ] hunk  4  old 71    -                "org.jcp.xml.dsig.internal.dom.DOMCanonicalXMLC14NMethod");
[code      ] hunk  4  new 71    +                "org.apache.jcp.xml.dsig.internal.dom.DOMCanonicalXMLC14NMethod");
[code      ] hunk  5  old 80    -                "org.jcp.xml.dsig.internal.dom.DOMCanonicalXMLC14NMethod");
[code      ] hunk  5  new 80    +                "org.apache.jcp.xml.dsig.internal.dom.DOMCanonicalXMLC14NMethod");
[code      ] hunk  6  old 89    -                "org.jcp.xml.dsig.internal.dom.DOMCanonicalXMLC14N11Method");
[code      ] hunk  6  new 89    +                "org.apache.jcp.xml.dsig.internal.dom.DOMCanonicalXMLC14N11Method");
[code      ] hunk  7  old 95    -                "org.jcp.xml.dsig.internal.dom.DOMCanonicalXMLC14N11Method");
[code      ] hunk  7  new 95    +                "org.apache.jcp.xml.dsig.internal.dom.DOMCanonicalXMLC14N11Method");
[code      ] hunk  8  old 101   -                "org.jcp.xml.dsig.internal.dom.DOMExcC14NMethod");
[code      ] hunk  8  new 101   +                "org.apache.jcp.xml.dsig.internal.dom.DOMExcC14NMethod");
[code      ] hunk  9  old 110   -                "org.jcp.xml.dsig.internal.dom.DOMExcC14NMethod");
[code      ] hunk  9  new 110   +                "org.apache.jcp.xml.dsig.internal.dom.DOMExcC14NMethod");
[code      ] hunk 10  old 119   -                "org.jcp.xml.dsig.internal.dom.DOMBase64Transform");
[code      ] hunk 10  new 119   +                "org.apache.jcp.xml.dsig.internal.dom.DOMBase64Transform");
[code      ] hunk 11  old 126   -                "org.jcp.xml.dsig.internal.dom.DOMEnvelopedTransform");
[code      ] hunk 11  new 126   +                "org.apache.jcp.xml.dsig.internal.dom.DOMEnvelopedTransform");
[code      ] hunk 12  old 133   -                "org.jcp.xml.dsig.internal.dom.DOMXPathFilter2Transform");
[code      ] hunk 12  new 133   +                "org.apache.jcp.xml.dsig.internal.dom.DOMXPathFilter2Transform");
[code      ] hunk 13  old 140   -                "org.jcp.xml.dsig.internal.dom.DOMXPathTransform");
[code      ] hunk 13  new 140   +                "org.apache.jcp.xml.dsig.internal.dom.DOMXPathTransform");
[code      ] hunk 14  old 147   -                "org.jcp.xml.dsig.internal.dom.DOMXSLTTransform");
[code      ] hunk 14  new 147   +                "org.apache.jcp.xml.dsig.internal.dom.DOMXSLTTransform");
```

#### 2. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/DigesterOutputStream.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/DigesterOutputStream.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 25    -package org.jcp.xml.dsig.internal;
[pkg/import] hunk  1  new 25    +package org.apache.jcp.xml.dsig.internal;
```

#### 3. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/MacOutputStream.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/MacOutputStream.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 19    -package org.jcp.xml.dsig.internal;
[pkg/import] hunk  1  new 19    +package org.apache.jcp.xml.dsig.internal;
```

#### 4. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/SignerOutputStream.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/SignerOutputStream.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 25    -package org.jcp.xml.dsig.internal;
[pkg/import] hunk  1  new 25    +package org.apache.jcp.xml.dsig.internal;
```

#### 5. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/AbstractDOMSignatureMethod.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/AbstractDOMSignatureMethod.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 20    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 20    +package org.apache.jcp.xml.dsig.internal.dom;
```

#### 6. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/ApacheCanonicalizer.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/ApacheCanonicalizer.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 25    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 25    +package org.apache.jcp.xml.dsig.internal.dom;
```

#### 7. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/ApacheData.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/ApacheData.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 25    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 25    +package org.apache.jcp.xml.dsig.internal.dom;
```

#### 8. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/ApacheNodeSetData.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/ApacheNodeSetData.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 25    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 25    +package org.apache.jcp.xml.dsig.internal.dom;
```

#### 9. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/ApacheOctetStreamData.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/ApacheOctetStreamData.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 25    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 25    +package org.apache.jcp.xml.dsig.internal.dom;
```

#### 10. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/ApacheTransform.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/ApacheTransform.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 25    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 25    +package org.apache.jcp.xml.dsig.internal.dom;
```

#### 11. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMBase64Transform.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/DOMBase64Transform.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 25    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 25    +package org.apache.jcp.xml.dsig.internal.dom;
```

#### 12. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMCanonicalXMLC14N11Method.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/DOMCanonicalXMLC14N11Method.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 25    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 25    +package org.apache.jcp.xml.dsig.internal.dom;
```

#### 13. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMCanonicalXMLC14NMethod.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/DOMCanonicalXMLC14NMethod.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 25    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 25    +package org.apache.jcp.xml.dsig.internal.dom;
```

#### 14. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMCanonicalizationMethod.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/DOMCanonicalizationMethod.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 25    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 25    +package org.apache.jcp.xml.dsig.internal.dom;
```

#### 15. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMCryptoBinary.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/DOMCryptoBinary.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 25    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 25    +package org.apache.jcp.xml.dsig.internal.dom;
```

#### 16. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMDigestMethod.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/DOMDigestMethod.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 25    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 25    +package org.apache.jcp.xml.dsig.internal.dom;
```

#### 17. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMEnvelopedTransform.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/DOMEnvelopedTransform.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 25    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 25    +package org.apache.jcp.xml.dsig.internal.dom;
```

#### 18. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMExcC14NMethod.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/DOMExcC14NMethod.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 25    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 25    +package org.apache.jcp.xml.dsig.internal.dom;
```

#### 19. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMHMACSignatureMethod.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/DOMHMACSignatureMethod.java`
- Hunks: 2 (2 with hand-validated labels); bug-fix lines: 4

```text
[pkg/import] hunk  1  old 25    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 25    +package org.apache.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  2  old 44    -import org.jcp.xml.dsig.internal.MacOutputStream;
[pkg/import] hunk  2  new 44    +import org.apache.jcp.xml.dsig.internal.MacOutputStream;
```

#### 20. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMKeyInfo.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/DOMKeyInfo.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 25    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 25    +package org.apache.jcp.xml.dsig.internal.dom;
```

#### 21. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMKeyInfoFactory.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/DOMKeyInfoFactory.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 25    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 25    +package org.apache.jcp.xml.dsig.internal.dom;
```

#### 22. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMKeyName.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/DOMKeyName.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 25    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 25    +package org.apache.jcp.xml.dsig.internal.dom;
```

#### 23. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMKeyValue.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/DOMKeyValue.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 25    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 25    +package org.apache.jcp.xml.dsig.internal.dom;
```

#### 24. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMManifest.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/DOMManifest.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 25    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 25    +package org.apache.jcp.xml.dsig.internal.dom;
```

#### 25. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMPGPData.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/DOMPGPData.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 25    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 25    +package org.apache.jcp.xml.dsig.internal.dom;
```

#### 26. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMReference.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/DOMReference.java`
- Hunks: 2 (2 with hand-validated labels); bug-fix lines: 4

```text
[pkg/import] hunk  1  old 32    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 32    +package org.apache.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  2  old 49    -import org.jcp.xml.dsig.internal.DigesterOutputStream;
[pkg/import] hunk  2  new 49    +import org.apache.jcp.xml.dsig.internal.DigesterOutputStream;
```

#### 27. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMRetrievalMethod.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/DOMRetrievalMethod.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 32    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 32    +package org.apache.jcp.xml.dsig.internal.dom;
```

#### 28. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMSignatureMethod.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/DOMSignatureMethod.java`
- Hunks: 2 (2 with hand-validated labels); bug-fix lines: 4

```text
[pkg/import] hunk  1  old 25    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 25    +package org.apache.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  2  old 37    -import org.jcp.xml.dsig.internal.SignerOutputStream;
[pkg/import] hunk  2  new 37    +import org.apache.jcp.xml.dsig.internal.SignerOutputStream;
```

#### 29. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMSignatureProperties.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/DOMSignatureProperties.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 25    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 25    +package org.apache.jcp.xml.dsig.internal.dom;
```

#### 30. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMSignatureProperty.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/DOMSignatureProperty.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 25    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 25    +package org.apache.jcp.xml.dsig.internal.dom;
```

#### 31. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMSignedInfo.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/DOMSignedInfo.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 25    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 25    +package org.apache.jcp.xml.dsig.internal.dom;
```

#### 32. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMStructure.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/DOMStructure.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 25    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 25    +package org.apache.jcp.xml.dsig.internal.dom;
```

#### 33. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMSubTreeData.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/DOMSubTreeData.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 25    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 25    +package org.apache.jcp.xml.dsig.internal.dom;
```

#### 34. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMTransform.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/DOMTransform.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 25    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 25    +package org.apache.jcp.xml.dsig.internal.dom;
```

#### 35. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMURIDereferencer.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/DOMURIDereferencer.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 25    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 25    +package org.apache.jcp.xml.dsig.internal.dom;
```

#### 36. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMUtils.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/DOMUtils.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 25    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 25    +package org.apache.jcp.xml.dsig.internal.dom;
```

#### 37. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMX509Data.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/DOMX509Data.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 25    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 25    +package org.apache.jcp.xml.dsig.internal.dom;
```

#### 38. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMX509IssuerSerial.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/DOMX509IssuerSerial.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 25    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 25    +package org.apache.jcp.xml.dsig.internal.dom;
```

#### 39. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMXMLObject.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/DOMXMLObject.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 25    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 25    +package org.apache.jcp.xml.dsig.internal.dom;
```

#### 40. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMXMLSignature.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/DOMXMLSignature.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 32    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 32    +package org.apache.jcp.xml.dsig.internal.dom;
```

#### 41. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMXMLSignatureFactory.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/DOMXMLSignatureFactory.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 25    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 25    +package org.apache.jcp.xml.dsig.internal.dom;
```

#### 42. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMXPathFilter2Transform.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/DOMXPathFilter2Transform.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 32    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 32    +package org.apache.jcp.xml.dsig.internal.dom;
```

#### 43. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMXPathTransform.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/DOMXPathTransform.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 25    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 25    +package org.apache.jcp.xml.dsig.internal.dom;
```

#### 44. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/DOMXSLTTransform.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/DOMXSLTTransform.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 25    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 25    +package org.apache.jcp.xml.dsig.internal.dom;
```

#### 45. ONLY PACKAGE/IMPORT: `src/main/java/org/apache/jcp/xml/dsig/internal/dom/Utils.java`

- Mode `R`, renamed from `src/main/java/org/jcp/xml/dsig/internal/dom/Utils.java`
- Hunks: 1 (1 with hand-validated labels); bug-fix lines: 2

```text
[pkg/import] hunk  1  old 25    -package org.jcp.xml.dsig.internal.dom;
[pkg/import] hunk  1  new 25    +package org.apache.jcp.xml.dsig.internal.dom;
```

