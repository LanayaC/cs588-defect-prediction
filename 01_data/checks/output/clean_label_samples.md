# Clean-label samples (3 random clean-buggy files per project, seed 588)

Each sample: the file on a prediction date, then every validated fix commit inside the 6-month label window that changed it (or a file it was renamed into) with at least one hand-validated bug-fixing line. Lines shown are exactly the lines listed in `hunk.lines_verified["bugfix"]` (at most 12 per sample).

## ant-ivy

319 clean-buggy file-dates over 133 files; main branch `master`.

### ant-ivy #1: `src/java/org/apache/ivy/util/url/IvyAuthenticator.java`

Prediction date 2007-07-01 (oldest); label window 2007-07-01 to 2008-01-01; label = 1, label_clean = 1.

- **Fix commit** `563e233cf21f` on 2007-09-21: FIX: Ivy:retrieve fails through proxy server (IVY-529)
- **Bug ID**: IVY-529 (Ivy:retrieve fails through proxy server)
- **Hand-labelled bug-fix lines** (27):

```diff
-        Credentials c = CredentialsStore.INSTANCE.getCredentials(getRequestingPrompt(),
-            getRequestingHost());
-        Message.debug("authentication: k='"
-                + Credentials.buildKey(getRequestingPrompt(), getRequestingHost()) + "' c='" + c
-                + "'");
-        return c != null ? new PasswordAuthentication(c.getUserName(), c.getPasswd().toCharArray())
-                : null;
+        PasswordAuthentication result = null;
+        String proxyHost = System.getProperty("http.proxyHost");
+        if (getRequestingHost().equals(proxyHost)) {
+            String proxyUser = System.getProperty("http.proxyUser");
+            if ((proxyUser != null) && (proxyUser.trim().length() > 0)) {
... 15 more
```

### ant-ivy #2: `src/java/org/apache/ivy/ant/IvyReport.java`

Prediction date 2009-01-01 (oldest); label window 2009-01-01 to 2009-07-01; label = 1, label_clean = 1.

- **Fix commit** `2d5b2326b24f` on 2009-06-18: FIX: [originalname] not expanded during retrieve when module descriptor contains extra attributes (IVY-1096)
- **Bug ID**: IVY-1096 ([originalname] not expanded during retrieve when module descriptor contains extra attribut)
- **Hand-labelled bug-fix lines** (2):

```diff
-            mRevId.getRevision(), "", "", ext, conf, mRevId.getAttributes());
+            mRevId.getRevision(), "", "", ext, conf, mRevId.getAttributes(), null);
```

### ant-ivy #3: `src/java/org/apache/ivy/plugins/latest/LatestRevisionStrategy.java`

Prediction date 2012-07-01 (middle); label window 2012-07-01 to 2013-01-01; label = 1, label_clean = 1.

- **Fix commit** `d6c57d547c4c` on 2012-08-23: FIX: Ivy descriptors are merged incorrectly when there is an <exclude> element (IVY-1356)
- **Bug ID**: IVY-1356 (ivy descriptors are merged incorrectly)
- **Hand-labelled bug-fix lines** (4):

```diff
-            if (vmatcher.isDynamic(mrid1)) {
+            if (vmatcher.isDynamic(mrid1) && vmatcher.isDynamic(mrid2)) {
+                return vmatcher.compare(mrid1, mrid2, mridComparator);
+            } else if (vmatcher.isDynamic(mrid1)) {
```

## commons-math

270 clean-buggy file-dates over 227 files; main branch `master`.

### commons-math #1: `src/main/java/org/apache/commons/math/stat/descriptive/SummaryStatistics.java`

Prediction date 2011-07-01 (oldest); label window 2011-07-01 to 2012-01-01; label = 1, label_clean = 1.

- **Fix commit** `118f0cc0856a` on 2011-11-27: Fixed errors in SummaryStatistics causing overriden statistics not to be updated if the supplied impls are com
- **Bug ID**: MATH-691 (Statistics.setVarianceImpl makes getStandardDeviation produce NaN)
- **Hand-labelled bug-fix lines** (6):

```diff
-        if (!(meanImpl instanceof Mean)) {
+        if (meanImpl != mean) {
-        if (!(varianceImpl instanceof Variance)) {
+        if (varianceImpl != variance) {
-        if (!(geoMeanImpl instanceof GeometricMean)) {
+        if (geoMeanImpl != geoMean) {
```

### commons-math #2: `src/java/org/apache/commons/math/linear/BigMatrixImpl.java`

Prediction date 2008-01-01 (oldest); label window 2008-01-01 to 2008-07-01; label = 1, label_clean = 1.

- **Fix commit** `6f4e48d42aa8` on 2008-06-17: fixed dimension error in operate method for RealMatrixImpl and BigMatrixImpl
- **Bug ID**: MATH-209 (RealMatrixImpl#operate gets result vector dimensions wrong)
- **Hand-labelled bug-fix lines** (2):

```diff
-        final BigDecimal[] out = new BigDecimal[v.length];
+        final BigDecimal[] out = new BigDecimal[nRows];
```

### commons-math #3: `src/main/java/org/apache/commons/math/analysis/interpolation/MicrosphereInterpolator.java`

Prediction date 2010-07-01 (oldest); label window 2010-07-01 to 2011-01-01; label = 1, label_clean = 1.

- **Fix commit** `45f683a43652` on 2010-07-05: MATH-361
- **Bug ID**: MATH-361 (Localization and Error Handling); MATH-382 (Wrong variable in precondition check)
- **Hand-labelled bug-fix lines** (8):

```diff
-import org.apache.commons.math.MathRuntimeException;
+import org.apache.commons.math.exception.NotPositiveException;
-        if (microsphereElements < 0) {
-            throw MathRuntimeException.createIllegalArgumentException(
-                LocalizedFormats.NON_POSITIVE_MICROSPHERE_ELEMENTS,
-                microsphereElements);
+        if (elements <= 0) {
+            throw new NotStrictlyPositiveException(elements);
```

## wss4j

232 clean-buggy file-dates over 178 files; main branch `trunk`.

### wss4j #1: `ws-security-stax/src/main/java/org/apache/ws/security/stax/impl/securityToken/X509DataSecurityToken.java`

Prediction date 2013-01-01 (middle); label window 2013-01-01 to 2013-07-01; label = 1, label_clean = 1.

- **Fix commit** `454d82a8ffb3` on 2013-06-08: - WSS-442
- **Bug ID**: WSS-442 ("Never" Token Inclustion is not handled correctly (for X.509 tokens))
- (changed under its later name `ws-security-stax/src/main/java/org/apache/wss4j/stax/impl/securityToken/X509IssuerSerialTokenImpl.java`)
- **Hand-labelled bug-fix lines** (61):

```diff
-import org.apache.xml.security.stax.ext.XMLSecurityUtils;
-import org.apache.xml.security.stax.impl.util.UnsynchronizedByteArrayInputStream;
-public class X509DataSecurityTokenImpl extends X509SecurityTokenImpl {
+public class X509IssuerSerialTokenImpl extends X509SecurityTokenImpl {
-import org.apache.xml.security.binding.xmldsig.X509DataType;
-    private final X509DataType x509DataType;
+    private final X509IssuerSerialType x509IssuerSerialType;
-    X509DataSecurityTokenImpl(WSInboundSecurityContext wsInboundSecurityContext, Crypto crypto, CallbackHandler callbackHandler,
-                              X509DataType x509DataType, String id, WSSecurityTokenConstants.KeyIdentifier keyIdentifier,
-                              WSSSecurityProperties securityProperties) {
-        super(WSSecurityTokenConstants.X509V3Token, wsInboundSecurityContext, crypto, callbackHandler, id, keyIdentifier, securityPropertie
-        this.x509DataType = x509DataType;
... 49 more
```

### wss4j #2: `ws-security-stax/src/main/java/org/apache/wss4j/stax/ext/OutboundWSSec.java`

Prediction date 2014-01-01 (middle); label window 2014-01-01 to 2014-07-01; label = 1, label_clean = 1.

- **Fix commit** `9395a98aadc1` on 2014-01-13: WSS-468 - Symmetric Binding + EncryptBeforeSigning puts the Signature in front of the EncryptedKey
- **Bug ID**: WSS-468 (Symmetric Binding + EncryptBeforeSigning puts the Signature in front of the EncryptedKey)
- **Hand-labelled bug-fix lines** (16):

```diff
+                    EncryptedKeyOutputProcessor encryptedKeyOutputProcessor = null;
+                    EncryptedKeyOutputProcessor encryptedKeyOutputProcessor = null;
-                        final EncryptedKeyOutputProcessor encryptedKeyOutputProcessor = new EncryptedKeyOutputProcessor();
+                        encryptedKeyOutputProcessor = new EncryptedKeyOutputProcessor();
-                        final EncryptedKeyOutputProcessor encryptedKeyOutputProcessor = new EncryptedKeyOutputProcessor();
+                        encryptedKeyOutputProcessor = new EncryptedKeyOutputProcessor();
+                    if (encryptedKeyOutputProcessor == null) {
+                        final ReferenceListOutputProcessor referenceListOutputProcessor = new ReferenceListOutputProcessor();
+                        referenceListOutputProcessor.addAfterProcessor(EncryptEndingOutputProcessor.class.getName());
+                        initializeOutputProcessor(outputProcessorChain, referenceListOutputProcessor, action);
+                    }
+                    if (encryptedKeyOutputProcessor == null) {
... 4 more
```

### wss4j #3: `ws-security-stax/src/main/java/org/apache/wss4j/stax/impl/processor/output/TimestampOutputProcessor.java`

Prediction date 2015-07-01 (middle); label window 2015-07-01 to 2016-01-01; label = 1, label_clean = 1.

- **Fix commit** `59a8c92f883e` on 2015-09-11: [WSS-553] <wsu:Expires> and <wsu:created> elements not use UTC time format - Applying patch from Jim Ma - Than
- **Bug ID**: WSS-553 (<wsu:Expires> and <wsu:Created> elements not use UTC time format)
- **Hand-labelled bug-fix lines** (4):

```diff
-            XMLGregorianCalendar created = WSSConstants.datatypeFactory.newXMLGregorianCalendar(new GregorianCalendar());
+            XMLGregorianCalendar created = WSSConstants.datatypeFactory.newXMLGregorianCalendar(new GregorianCalendar(TimeZone.getTimeZone(
-            GregorianCalendar expiresCalendar = new GregorianCalendar();
+            GregorianCalendar expiresCalendar = new GregorianCalendar(TimeZone.getTimeZone("UTC"));
```

## commons-vfs

124 clean-buggy file-dates over 99 files; main branch `master`.

### commons-vfs #1: `core/src/main/java/org/apache/commons/vfs2/provider/ram/RamFileObject.java`

Prediction date 2011-07-01 (oldest); label window 2011-07-01 to 2012-01-01; label = 1, label_clean = 1.

- **Fix commit** `6ca3a1f3d898` on 2011-09-25: Fix VFS-359 - Don't delete a RamFileObject if it is open
- **Bug ID**: VFS-359 (It is possible to delete a ram://file (RamFileObject) while using a RandomAccessContent.)
- **Hand-labelled bug-fix lines** (3):

```diff
+        if (this.isContentOpen()) {
+            throw new FileSystemException(this.getName() + " cannot be deleted while the file is openg");
+        }
```

### commons-vfs #2: `src/java/org/apache/commons/vfs/provider/local/LocalFile.java`

Prediction date 2006-07-01 (oldest); label window 2006-07-01 to 2007-01-01; label = 1, label_clean = 1.

- **Fix commit** `e9f926a4bdc3` on 2006-10-02: VFS-73: fix for handling move operations where only the case of the file changes (ie on windows filesytems)
- **Bug ID**: VFS-73 (FileObject.moveTo() destroys data when changing case)
- **Hand-labelled bug-fix lines** (22):

```diff
+    protected boolean doIsSameFile(FileObject destFile) throws FileSystemException
+    {
+        if (!FileObjectUtils.isInstanceOf(destFile, LocalFile.class))
+        {
+            return false;
+        }
+        LocalFile destLocalFile = (LocalFile) FileObjectUtils.getAbstractFileObject(destFile);
+        if (!exists() || !destLocalFile.exists())
+        {
+            return false;
+        }
+        try
... 10 more
```

(1 more fix commit(s) with bug-fix lines in this window, not shown)

### commons-vfs #3: `core/src/main/java/org/apache/commons/vfs/provider/ram/RamFileObject.java`

Prediction date 2010-07-01 (oldest); label window 2010-07-01 to 2011-01-01; label = 1, label_clean = 1.

- **Fix commit** `038ee4d10d4b` on 2010-11-02: VFS-326 Multi-threading issues - make private fields final where possible
- **Bug ID**: VFS-326 (Multi-threading issues)
- **Hand-labelled bug-fix lines** (2):

```diff
-    private RamFileSystem fs;
+    private final RamFileSystem fs;
```

## commons-configuration

125 clean-buggy file-dates over 70 files; main branch `master`.

### commons-configuration #1: `src/java/org/apache/commons/configuration/web/ServletConfiguration.java`

Prediction date 2007-01-01 (oldest); label window 2007-01-01 to 2007-07-01; label = 1, label_clean = 1.

- **Fix commit** `1d4504253d7e` on 2007-03-06: CONFIGURATION-256: MapConfiguration and the web-based configurations now treat escaped list delimiters correct
- **Bug ID**: CONFIGURATION-256 (MapConfiguration does not decode escaped Delimiters)
- **Hand-labelled bug-fix lines** (1):

```diff
-            value = list.size() > 1 ? list : value;
```

### commons-configuration #2: `src/java/org/apache/commons/configuration/INIConfiguration.java`

Prediction date 2008-01-01 (oldest); label window 2008-01-01 to 2008-07-01; label = 1, label_clean = 1.

- **Fix commit** `9b637536d59e` on 2008-02-09: CONFIGURATION-306: INIConfiguration now keeps whitespaces in property values that are quoted
- **Bug ID**: CONFIGURATION-306 (INIConfiguration: Quoted values should not be trimmed)
- **Hand-labelled bug-fix lines** (7):

```diff
-        return result.toString().trim();
+        String v = result.toString();
+        if(!quoted)
+        {
+            v = v.trim();
+        }
+        return v;
```

### commons-configuration #3: `src/java/org/apache/commons/configuration/ConfigurationUtils.java`

Prediction date 2010-01-01 (oldest); label window 2010-01-01 to 2010-07-01; label = 1, label_clean = 1.

- **Fix commit** `24026c1569c7` on 2010-05-29: CONFIGURATION-415: Files with a plus character in their names are now handled correctly. Copied code from the 
- **Bug ID**: CONFIGURATION-415 (ConfigurationUtils.fileFromURL mangles files with '+' (plus sign) in the name)
- **Hand-labelled bug-fix lines** (28):

```diff
-    private static final String ENCODING = "UTF-8";
-import java.net.URLDecoder;
-            return null;
+            String filename = url.getFile().replace('/', File.separatorChar);
+            int pos = 0;
+            while ((pos = filename.indexOf('%', pos)) >= 0)
+            {
+                if (pos + 2 < filename.length())
+                {
+                    String hexStr = filename.substring(pos + 1, pos + 3);
+                    char ch = (char) Integer.parseInt(hexStr, 16);
+                    filename = filename.substring(0, pos) + ch
... 16 more
```

## opennlp

123 clean-buggy file-dates over 98 files; main branch `master`.

### opennlp #1: `opennlp-tools/src/main/java/opennlp/tools/formats/EvalitaNameSampleStreamFactory.java`

Prediction date 2014-01-01 (middle); label window 2014-01-01 to 2014-07-01; label = 1, label_clean = 1.

- **Fix commit** `a018610a43c4` on 2014-02-18: OPENNLP-600 Updated streams to use the InputStreamFactory instead of using InputStream directly.
- **Bug ID**: OPENNLP-600 (java.io.IOException with POSTaggerTrainer.conllx when -gram option is used)
- **Hand-labelled bug-fix lines** (7):

```diff
-        CmdLineUtil.openInFile(params.getData()), typesToGenerate);
+    try {
+          CmdLineUtil.createInputStreamFactory(params.getData()), typesToGenerate);
+    } catch (IOException e) {
+      throw CmdLineUtil.createObjectStreamError(e);
+    }
+import java.io.IOException;
```

### opennlp #2: `opennlp-uima/src/main/java/opennlp/uima/tokenize/TokenizerTrainer.java`

Prediction date 2011-01-01 (oldest); label window 2011-01-01 to 2011-07-01; label = 1, label_clean = 1.

- **Fix commit** `77611e5e8031` on 2011-04-05: OPENNLP-151 Fixed NPE through incorrectly declared local variable
- **Bug ID**: OPENNLP-151 (TokenizerTrainer throws NPE)
- **Hand-labelled bug-fix lines** (2):

```diff
-    Boolean isSkipAlphaNumerics =
+    isSkipAlphaNumerics =
```

### opennlp #3: `opennlp-tools/src/main/java/opennlp/tools/cmdline/parser/ParserTool.java`

Prediction date 2014-01-01 (middle); label window 2014-01-01 to 2014-07-01; label = 1, label_clean = 1.

- **Fix commit** `1703abc2d8e6` on 2014-02-04: OPENNLP-600
- **Bug ID**: OPENNLP-600 (java.io.IOException with POSTaggerTrainer.conllx when -gram option is used)
- **Hand-labelled bug-fix lines** (6):

```diff
-      ObjectStream<String> lineStream =
-        new PlainTextByLineStream(new InputStreamReader(System.in));
-      PerformanceMonitor perfMon = new PerformanceMonitor(System.err, "sent");
-      perfMon.start();
+      ObjectStream<String> lineStream = null;
+        lineStream = new PlainTextByLineStream(new MockInputStreamFactory(System.in), "UTF-8");
```

## santuario-java

78 clean-buggy file-dates over 64 files; main branch `trunk`.

### santuario-java #1: `src/main/java/org/apache/xml/security/signature/reference/ReferenceSubTreeData.java`

Prediction date 2013-01-01 (middle); label window 2013-01-01 to 2013-07-01; label = 1, label_clean = 1.

- **Fix commit** `1cfd0189d6d0` on 2013-03-07: [SANTUARIO-353] - ReferenceSubTreeData.iterator() does not return nodes in document order
- **Bug ID**: SANTUARIO-353 (ReferenceSubTreeData.iterator() does not return nodes in document order)
- **Hand-labelled bug-fix lines** (2):

```diff
+                    nodeSet.add(node);
-                    nodeSet.add(node);
```

### santuario-java #2: `src/main/java/org/apache/xml/security/c14n/implementations/CanonicalizerPhysical.java`

Prediction date 2017-01-01 (middle); label window 2017-01-01 to 2017-07-01; label = 1, label_clean = 1.

- **Fix commit** `263e1a221a4d` on 2017-04-27: SANTUARIO-463 - ConcurrentModificationException from Canonicalizer.canonicalize
- **Bug ID**: SANTUARIO-463 (ConcurrentModificationException from Canonicalizer.canonicalize)
- **Hand-labelled bug-fix lines** (4):

```diff
-import java.util.Iterator;
+import java.util.Map;
+import org.w3c.dom.DOMException;
-    private final SortedSet<Attr> result = new TreeSet<Attr>(COMPARE);
```

### santuario-java #3: `src/main/java/org/apache/xml/security/c14n/implementations/Canonicalizer20010315Excl.java`

Prediction date 2017-01-01 (middle); label window 2017-01-01 to 2017-07-01; label = 1, label_clean = 1.

- **Fix commit** `263e1a221a4d` on 2017-04-27: SANTUARIO-463 - ConcurrentModificationException from Canonicalizer.canonicalize
- **Bug ID**: SANTUARIO-463 (ConcurrentModificationException from Canonicalizer.canonicalize)
- **Hand-labelled bug-fix lines** (7):

```diff
-import java.util.Iterator;
+import java.io.OutputStream;
+import java.util.Map;
-import org.apache.xml.security.utils.Constants;
+import org.w3c.dom.DOMException;
-    private static final String XML_LANG_URI = Constants.XML_LANG_SPACE_SpecNS;
-    private final SortedSet<Attr> result = new TreeSet<Attr>(COMPARE);
```

## commons-compress

113 clean-buggy file-dates over 48 files; main branch `master`.

### commons-compress #1: `src/main/java/org/apache/commons/compress/archivers/zip/UnrecognizedExtraField.java`

Prediction date 2014-01-01 (middle); label window 2014-01-01 to 2014-07-01; label = 1, label_clean = 1.

- **Fix commit** `5ab06da27113` on 2014-04-18: COMPRESS-273 sprinkle in a few null checks
- **Bug ID**: COMPRESS-273 (NullPointerException when creation fields/entries from scratch)
- **Hand-labelled bug-fix lines** (2):

```diff
-        return new ZipShort(localData.length);
+        return new ZipShort(localData != null ? localData.length : 0);
```

### commons-compress #2: `src/main/java/org/apache/commons/compress/archivers/zip/ZipArchiveEntry.java`

Prediction date 2010-01-01 (oldest); label window 2010-01-01 to 2010-07-01; label = 1, label_clean = 1.

- **Fix commit** `5066e9aeb98f` on 2010-01-07: ZipArchiveEntry#equals is broken if the String-arg constructor is used.  COMPRESS-94 - submitted by Anon Devs
- **Bug ID**: COMPRESS-94 (Creating zip files with many entries will ocassionally produce corrupted output)
- **Hand-labelled bug-fix lines** (11):

```diff
+        setName(name);
-        super("");
+        this("");
-        if (name == null) {
-            if (other.name != null) {
+        String myName = getName();
+        String otherName = other.getName();
+        if (myName == null) {
+            if (otherName != null) {
-        } else if (!name.equals(other.name)) {
+        } else if (!myName.equals(otherName)) {
```

- **Fix commit** `7be979633a4a` on 2010-01-26: complete equals implementation.  COMPRESS-94
- **Bug ID**: COMPRESS-94 (Creating zip files with many entries will ocassionally produce corrupted output)
- **Hand-labelled bug-fix lines** (23):

```diff
+import java.util.Arrays;
... 22 more
```

(1 more fix commit(s) with bug-fix lines in this window, not shown)

### commons-compress #3: `src/main/java/org/apache/commons/compress/compressors/bzip2/BZip2CompressorInputStream.java`

Prediction date 2015-01-01 (middle); label window 2015-01-01 to 2015-07-01; label = 1, label_clean = 1.

- **Fix commit** `5cf68bdc46c7` on 2015-02-20: return 0 from read when asked to read 0 bytes - COMPRESS-309
- **Bug ID**: COMPRESS-309 (BZip2CompressorInputStream return value wrong when told to read to a full buffer.)
- **Hand-labelled bug-fix lines** (3):

```diff
+        if (len == 0) {
+            return 0;
+        }
```

## commons-net

80 clean-buggy file-dates over 49 files; main branch `master`.

### commons-net #1: `src/main/java/org/apache/commons/net/pop3/POP3SClient.java`

Prediction date 2012-01-01 (middle); label window 2012-01-01 to 2012-07-01; label = 1, label_clean = 1.

- **Fix commit** `8215881d49fc` on 2012-01-05: NET-430 Can't login to POP3S Server using explicit mode
- **Bug ID**: NET-430 (Can't login to POP3S Server using explicit mode)
- **Hand-labelled bug-fix lines** (6):

```diff
+import java.io.BufferedWriter;
+import java.io.InputStreamReader;
+import java.io.OutputStreamWriter;
+import org.apache.commons.net.io.CRLFLineReader;
+        _reader = new CRLFLineReader(new InputStreamReader(_input_, _DEFAULT_ENCODING));
+        _writer = new BufferedWriter(new OutputStreamWriter(_output_, _DEFAULT_ENCODING));
```

### commons-net #2: `src/main/java/org/apache/commons/net/ftp/parser/UnixFTPEntryParser.java`

Prediction date 2011-01-01 (oldest); label window 2011-01-01 to 2011-07-01; label = 1, label_clean = 1.

- **Fix commit** `92a49d9f0465` on 2011-03-10: NET-365 FTPClient.listFiles() does not work properly, if remote server speaks German.
- **Bug ID**: NET-365 (FTPClient.listFiles() does not work properly, if remote server speaks German)
- **Hand-labelled bug-fix lines** (2):

```diff
-        + "((?:\\d+[-/]\\d+[-/]\\d+)|(?:[a-zA-Z]{3}\\s+\\d{1,2})|(?:\\d{1,2}\\s+[a-zA-Z]{3}))\\s+"
+        + "((?:\\d+[-/]\\d+[-/]\\d+)|(?:\\S{3}\\s+\\d{1,2})|(?:\\d{1,2}\\s+\\S{3}))\\s+"
```

### commons-net #3: `src/main/java/org/apache/commons/net/nntp/NNTP.java`

Prediction date 2011-01-01 (oldest); label window 2011-01-01 to 2011-07-01; label = 1, label_clean = 1.

- **Fix commit** `8dbb4478ddaa` on 2011-03-09: NET-276 NNTPClient has problems with group listings for large groups.
- **Bug ID**: NET-276 (NNTPClient has problems with group listings for large groups.)
- **Hand-labelled bug-fix lines** (16):

```diff
-    public int article(int articleNumber) throws IOException
+    public int article(long articleNumber) throws IOException
-        return sendCommand(NNTPCommand.ARTICLE, Integer.toString(articleNumber));
+        return sendCommand(NNTPCommand.ARTICLE, Long.toString(articleNumber));
-    public int body(int articleNumber) throws IOException
+    public int body(long articleNumber) throws IOException
-        return sendCommand(NNTPCommand.BODY, Integer.toString(articleNumber));
+        return sendCommand(NNTPCommand.BODY, Long.toString(articleNumber));
-    public int head(int articleNumber) throws IOException
+    public int head(long articleNumber) throws IOException
-        return sendCommand(NNTPCommand.HEAD, Integer.toString(articleNumber));
+        return sendCommand(NNTPCommand.HEAD, Long.toString(articleNumber));
... 4 more
```

(1 more fix commit(s) with bug-fix lines in this window, not shown)

## commons-jcs

101 clean-buggy file-dates over 86 files; main branch `master`.

### commons-jcs #1: `src/java/org/apache/jcs/auxiliary/disk/indexed/IndexedDiskCache.java`

Prediction date 2007-01-01 (oldest); label window 2007-01-01 to 2007-07-01; label = 1, label_clean = 1.

- **Fix commit** `c56eedd7733d` on 2007-03-19: FIXED JCS-15
- **Bug ID**: JCS-15 (Removing entries using a name group does not remove them from the disk cache.)
- **Hand-labelled bug-fix lines** (4):

```diff
+        if ( key == null )
+        {
+            return false;
+        }
```

### commons-jcs #2: `src/java/org/apache/commons/jcs/auxiliary/remote/AbstractRemoteAuxiliaryCache.java`

Prediction date 2014-01-01 (middle); label window 2014-01-01 to 2014-07-01; label = 1, label_clean = 1.

- **Fix commit** `3842ab2ea568` on 2014-01-06: Fix JCS-102: Reworked the interfaces to make the group cache typesafe
- **Bug ID**: JCS-102 (JCS.getGroupKeys() always triggers a\ ClassCastException)
- **Hand-labelled bug-fix lines** (5):

```diff
-    public Set<K> getGroupKeys( String groupName )
-        throws java.rmi.RemoteException, IOException
-    {
-        return getRemoteCacheService().getGroupKeys( cacheName, groupName );
-    }
```

### commons-jcs #3: `src/java/org/apache/commons/jcs/access/CacheAccess.java`

Prediction date 2014-01-01 (middle); label window 2014-01-01 to 2014-07-01; label = 1, label_clean = 1.

- **Fix commit** `3842ab2ea568` on 2014-01-06: Fix JCS-102: Reworked the interfaces to make the group cache typesafe
- **Bug ID**: JCS-102 (JCS.getGroupKeys() always triggers a\ ClassCastException)
- **Hand-labelled bug-fix lines** (138):

```diff
-import org.apache.commons.jcs.engine.behavior.ICompositeCacheAttributes;
-import org.apache.commons.jcs.engine.control.CompositeCacheManager;
-import org.apache.commons.jcs.engine.stats.behavior.ICacheStats;
+    extends AbstractCacheAccess<K, V>
-    private static CompositeCacheManager cacheMgr;
-        this.cacheControl = cacheControl;
-    }
-    public static <K extends Serializable, V extends Serializable> CacheAccess<K, V> defineRegion( String name )
-        throws CacheException
-    {
-        CompositeCache<K, V> cache = getCacheManager().getCache( name );
-        return new CacheAccess<K, V>( cache );
... 126 more
```

## giraph

106 clean-buggy file-dates over 89 files; main branch `trunk`.

### giraph #1: `giraph-core/src/main/java/org/apache/giraph/bsp/ImmutableOutputCommitter.java`

Prediction date 2013-07-01 (oldest); label window 2013-07-01 to 2014-01-01; label = 1, label_clean = 1.

- **Fix commit** `4b8fae2593e3` on 2013-10-11: GIRAPH-778: Testing with TestGraph is broken (majakabiljo)
- **Bug ID**: GIRAPH-778 (TestGraph is broken )
- **Hand-labelled bug-fix lines** (2):

```diff
-class ImmutableOutputCommitter extends OutputCommitter {
+public class ImmutableOutputCommitter extends OutputCommitter {
```

### giraph #2: `giraph-core/src/main/java/org/apache/giraph/conf/FloatConfOption.java`

Prediction date 2016-01-01 (middle); label window 2016-01-01 to 2016-07-01; label = 1, label_clean = 1.

- **Fix commit** `fe87b23fbd86` on 2016-06-08: GIRAPH-1069 Race condition in all *ConfOption classes
- **Bug ID**: GIRAPH-1069 (Race condition in all *ConfOption classes)
- **Hand-labelled bug-fix lines** (1):

```diff
-    AllOptions.add(this);
```

### giraph #3: `giraph-core/src/main/java/org/apache/giraph/zk/InProcessZooKeeperRunner.java`

Prediction date 2016-01-01 (middle); label window 2016-01-01 to 2016-07-01; label = 1, label_clean = 1.

- **Fix commit** `2185f5946edf` on 2016-06-21: GIRAPH-1076 Race condition in FileTxnSnapLog
- **Bug ID**: GIRAPH-1076 (Race condition in FileTxnSnapLog)
- **Hand-labelled bug-fix lines** (5):

```diff
+      serverRunner = new ZooKeeperServerRunner();
+      int port = serverRunner.start(config);
-      serverRunner = new ZooKeeperServerRunner();
-      return serverRunner.start(config);
+      return port;
```

## parquet-mr

109 clean-buggy file-dates over 96 files; main branch `master`.

### parquet-mr #1: `parquet-hadoop/src/main/java/org/apache/parquet/hadoop/ParquetReader.java`

Prediction date 2015-07-01 (oldest); label window 2015-07-01 to 2016-01-01; label = 1, label_clean = 1.

- **Fix commit** `e3b95020f777` on 2015-07-01: PARQUET-251: Binary column statistics error when reuse byte[] among rows
- **Bug ID**: PARQUET-251 (Binary column statistics error when reuse byte[] among rows)
- **Hand-labelled bug-fix lines** (2):

```diff
-          footer.getParquetMetadata().getFileMetaData().getKeyValueMetaData(),
+          footer.getParquetMetadata().getFileMetaData(),
```

### parquet-mr #2: `parquet-column/src/main/java/org/apache/parquet/column/impl/ColumnReaderImpl.java`

Prediction date 2015-07-01 (oldest); label window 2015-07-01 to 2016-01-01; label = 1, label_clean = 1.

- **Fix commit** `043fcde30026` on 2015-07-09: PARQUET-246: File recovery and work-arounds
- **Bug ID**: PARQUET-246 (ArrayIndexOutOfBoundsException with Parquet write version v2)
- **Hand-labelled bug-fix lines** (36):

```diff
+  private final ParsedVersion writerVersion;
+    ValuesReader previousReader = this.dataColumn;
+    this.currentEncoding = dataEncoding;
+  private Encoding currentEncoding;
+      if (CorruptDeltaByteArrays.requiresSequentialReads(writerVersion, currentEncoding) &&
+          e instanceof ArrayIndexOutOfBoundsException) {
+        throw new ParquetDecodingException("Read failure possibly due to " +
+            "PARQUET-246: try setting parquet.split.files to false",
+            new ParquetDecodingException(
+                format("Can't read value in column %s at value %d out of %d, " +
+                        "%d out of %d in currentPage. repetition level: " +
+                        "%d, definition level: %d",
... 24 more
```

### parquet-mr #3: `parquet-avro/src/main/java/org/apache/parquet/avro/AvroSchemaConverter.java`

Prediction date 2016-07-01 (middle); label window 2016-07-01 to 2017-01-01; label = 1, label_clean = 1.

- **Fix commit** `626014eaf093` on 2016-07-17: PARQUET-651: Improve Avro's isElementType check.
- **Bug ID**: PARQUET-651 (Parquet-avro fails to decode array of record with a single field name "element" correctly)
- **Hand-labelled bug-fix lines** (7):

```diff
+  Schema convert(GroupType parquetSchema) {
+    return convertFields(parquetSchema.getName(), parquetSchema.getFields());
+  }
+  AvroSchemaConverter(boolean assumeRepeatedIsListElement) {
+    this.assumeRepeatedIsListElement = assumeRepeatedIsListElement;
+    this.writeOldListStructure = WRITE_OLD_LIST_STRUCTURE_DEFAULT;
+  }
```

## commons-collections

54 clean-buggy file-dates over 49 files; main branch `master`.

### commons-collections #1: `src/java/org/apache/commons/collections/keyvalue/MultiKey.java`

Prediction date 2008-01-01 (oldest); label window 2008-01-01 to 2008-07-01; label = 1, label_clean = 1.

- **Fix commit** `d887c5913fdd` on 2008-05-30: Applying Joerg's final patch from COLLECTIONS-266, including the unit test that shows the problem and fixes th
- **Bug ID**: COLLECTIONS-266 (Issue with MultiKey when serialized/deserialized via RMI)
- **Hand-labelled bug-fix lines** (6):

```diff
+	private Object readResolve() {
+		calculateHashCode(keys);
+		return this;
+	}
-    private final int hashCode;
+    private transient int hashCode;
```

### commons-collections #2: `src/main/java/org/apache/commons/collections/map/ListOrderedMap.java`

Prediction date 2013-01-01 (middle); label window 2013-01-01 to 2013-07-01; label = 1, label_clean = 1.

- **Fix commit** `7df57879c92a` on 2013-06-24: COLLECTIONS-474 Exception in ListOrderedMap#putAll if map contains null values
- **Bug ID**: COLLECTIONS-474 (Exception in ListOrderedMap#putAll if map contains null values)
- (changed under its later name `src/main/java/org/apache/commons/collections4/map/ListOrderedMap.java`)
- **Hand-labelled bug-fix lines** (6):

```diff
-            final V old = put(index, entry.getKey(), entry.getValue());
-            if (old == null) {
+            final K key = entry.getKey();
+            final boolean contains = containsKey(key);
+            put(index, entry.getKey(), entry.getValue());
+            if (!contains) {
```

- **Fix commit** `fe63f95fbff4` on 2013-06-24: [COLLECTIONS-474] Added sanity checks, javadoc clarification, changelog entry.
- **Bug ID**: COLLECTIONS-474 (Exception in ListOrderedMap#putAll if map contains null values)
- (changed under its later name `src/main/java/org/apache/commons/collections4/map/ListOrderedMap.java`)
- **Hand-labelled bug-fix lines** (6):

```diff
+        if (index < 0 || index > insertOrder.size()) {
+            throw new IndexOutOfBoundsException("Index: " + index + ", Size: " + insertOrder.size());
+        }
+        if (index < 0 || index > insertOrder.size()) {
+            throw new IndexOutOfBoundsException("Index: " + index + ", Size: " + insertOrder.size());
+        }
```

### commons-collections #3: `src/main/java/org/apache/commons/collections4/functors/ForClosure.java`

Prediction date 2015-07-01 (middle); label window 2015-07-01 to 2016-01-01; label = 1, label_clean = 1.

- **Fix commit** `e585cd0433ae` on 2015-11-13: [COLLECTIONS-580] Removed serialization support for the identified unsafe classes in the collections4 branch.
- **Bug ID**: COLLECTIONS-580 (Arbitrary remote code execution with InvokerTransformer)
- **Hand-labelled bug-fix lines** (4):

```diff
-import java.io.Serializable;
-public class ForClosure<E> implements Closure<E>, Serializable {
-    private static final long serialVersionUID = -1190120533393621674L;
+public class ForClosure<E> implements Closure<E> {
```

## commons-bcel

58 clean-buggy file-dates over 52 files; main branch `master`.

### commons-bcel #1: `src/main/java/org/apache/bcel/verifier/structurals/Pass3bVerifier.java`

Prediction date 2015-01-01 (middle); label window 2015-01-01 to 2015-07-01; label = 1, label_clean = 1.

- **Fix commit** `9a09f41b03df` on 2015-03-07: Fix BCEL-188
- **Bug ID**: BCEL-188 (Invalid verification of the returned value of a method)
- **Hand-labelled bug-fix lines** (27):

```diff
+                            if (!((ReferenceType) returnedType).isCastableTo(m.getReturnType())) {
-import org.apache.bcel.generic.GETFIELD;
-import org.apache.bcel.generic.InvokeInstruction;
-import org.apache.bcel.generic.LoadInstruction;
+import org.apache.bcel.generic.ReferenceType;
-                InstructionHandle ihPrev = null;
-                ihPrev = ih.getPrev();
-                if (ihPrev != null)
-                {
-                    if( ihPrev.getInstruction() instanceof InvokeInstruction )
-                    {
-                        returnedType = ((InvokeInstruction)ihPrev.getInstruction()).getType(m.getConstantPool());
... 15 more
```

### commons-bcel #2: `src/main/java/org/apache/bcel/classfile/ConstantCP.java`

Prediction date 2015-07-01 (middle); label window 2015-07-01 to 2016-01-01; label = 1, label_clean = 1.

- **Fix commit** `763333c2572c` on 2015-07-19: BCEL-209
- **Bug ID**: BCEL-209 (Bug fixes and improvements to InvokeDynamic and BootStrapMethods implementation)
- **Hand-labelled bug-fix lines** (15):

```diff
+    public String getClass( ConstantPool cp ) {
+        return cp.constantToString(class_index, Constants.CONSTANT_Class);
+    }
-    public String getClass( ConstantPool cp ) {
-        return cp.constantToString(class_index, Constants.CONSTANT_Class);
+        this.class_index = bootstrap_method_attr_index;
+    }
+    public final int getNameAndTypeIndex() {
+        return name_and_type_index;
-    public final String toString() {
+    public String toString() {
-    public final int getNameAndTypeIndex() {
... 3 more
```

### commons-bcel #3: `src/main/java/org/apache/bcel/generic/PUTFIELD.java`

Prediction date 2015-07-01 (middle); label window 2015-07-01 to 2016-01-01; label = 1, label_clean = 1.

- **Fix commit** `763333c2572c` on 2015-07-19: BCEL-209
- **Bug ID**: BCEL-209 (Bug fixes and improvements to InvokeDynamic and BootStrapMethods implementation)
- **Hand-labelled bug-fix lines** (1):

```diff
-        v.visitNameSignatureInstruction(this);
```

## commons-io

46 clean-buggy file-dates over 25 files; main branch `master`.

### commons-io #1: `src/java/org/apache/commons/io/FileCleaner.java`

Prediction date 2006-07-01 (oldest); label window 2006-07-01 to 2007-01-01; label = 1, label_clean = 1.

- **Fix commit** `9c1839076252` on 2006-12-05: IO-99 - FileCleaner.exitWhenFinished, to allow the thread to be terminated
- **Bug ID**: IO-99 (FileCleaner thread never ends and cause memory leak in AS)
- **Hand-labelled bug-fix lines** (58):

```diff
-    private static Thread reaper = new Thread("File Reaper") {
-    static {
-        reaper.setPriority(Thread.MAX_PRIORITY);
-        reaper.setDaemon(true);
-        reaper.start();
-    }
-        public void run() {
-            for (;;) {
-                Tracker tracker = null;
-                try {
-                    tracker = (Tracker) q.remove();
-                } catch (Exception e) {
... 46 more
```

### commons-io #2: `src/main/java/org/apache/commons/io/output/TeeOutputStream.java`

Prediction date 2012-01-01 (middle); label window 2012-01-01 to 2012-07-01; label = 1, label_clean = 1.

- **Fix commit** `aad6359c39d5` on 2012-02-17: [IO-303] TeeOutputStream fails executing branch.close() when main.close() raised an exception.
- **Bug ID**: IO-303 (TeeOutputStream does not call branch.close() when main.close() throws an exception)
- **Hand-labelled bug-fix lines** (8):

```diff
-    public void close() throws IOException {
-        super.close();
+        try {
+            super.close();
+        } catch (IOException e) {
+            this.branch.close();
+            throw e;
+        }
```

- **Fix commit** `56c87a17189e` on 2012-02-17: [IO-303] TeeOutputStream fails executing branch.close() when main.close() raised an exception. Use a different
- **Bug ID**: IO-303 (TeeOutputStream does not call branch.close() when main.close() throws an exception)
- **Hand-labelled bug-fix lines** (4):

```diff
-        } catch (IOException e) {
+        } finally {
-            throw e;
-        this.branch.close();
```

### commons-io #3: `src/main/java/org/apache/commons/io/FileSystemUtils.java`

Prediction date 2016-01-01 (middle); label window 2016-01-01 to 2016-07-01; label = 1, label_clean = 1.

- **Fix commit** `d9406824aeba` on 2016-04-26: [IO-502] Exceptions are suppressed incorrectly when copying files. Fix NPEs due to the patch.
- **Bug ID**: IO-502 (Exceptions are suppressed incorrectly when copying files.)
- **Hand-labelled bug-fix lines** (12):

```diff
+            inr.close();
+            inr = null;
+            in.close();
+            in = null;
+            if (out != null) {
+                out.close();
+                out = null;
+            }
+            if (err != null) {
+                err.close();
+                err = null;
+            }
```

## gora

44 clean-buggy file-dates over 31 files; main branch `master`.

### gora #1: `gora-mongodb/src/main/java/org/apache/gora/mongodb/query/MongoDBResult.java`

Prediction date 2014-07-01 (oldest); label window 2014-07-01 to 2015-01-01; label = 1, label_clean = 1.

- **Fix commit** `f267370f1bb3` on 2014-11-01: GORA-389: Document or List mapping change cause NPE in clearDirty()
- **Bug ID**: GORA-389 (MongoStore: Document or List mapping change cause NPE in clearDirty())
- **Hand-labelled bug-fix lines** (3):

```diff
-    if (persistent != null) {
-      persistent.clearDirty();
-    }
```

### gora #2: `gora-cassandra/src/main/java/org/apache/gora/cassandra/serializers/GoraSerializerTypeInferer.java`

Prediction date 2014-07-01 (oldest); label window 2014-07-01 to 2015-01-01; label = 1, label_clean = 1.

- **Fix commit** `eedcfed9d3ef` on 2014-11-09: GORA-399
- **Bug ID**: GORA-399 (Gora-Cassandra should handle Strings inside Union types as CharSequences )
- **Hand-labelled bug-fix lines** (4):

```diff
+    } else if (value instanceof CharSequence) {
+      serializer = CharSequenceSerializer.get();
-    if (valueClass.equals(Utf8.class)) {
+    if (valueClass.equals(Utf8.class) || valueClass.equals(CharSequence.class)) {
```

### gora #3: `gora-core/src/main/java/org/apache/gora/compiler/GoraCompiler.java`

Prediction date 2013-01-01 (oldest); label window 2013-01-01 to 2013-07-01; label = 1, label_clean = 1.

- **Fix commit** `da8c98355f56` on 2013-06-14: GORA-174 GORA compiler does not handle [string, null] unions in the AVRO schema
- **Bug ID**: GORA-174 (GORA compiler does not handle ["string", "null"] unions in the AVRO schema)
- **Hand-labelled bug-fix lines** (18):

```diff
+            break;
+          case UNION:
+            fieldType = type(fieldSchema);
+            line(1, "public "+unbox(field.schema())+" get" +camelKey+"() {");
+            line(2, "return ("+unbox(field.schema())+") get("+i+");");
+            line(1, "}");
+            for (Schema s : fieldSchema.getTypes()) {
+              if (s.getType().equals(Schema.Type.NULL)) continue ;
+              String unionFieldType = type(s);
+              line(1, "public void set"+camelKey+"("+unionFieldType+" value) {");
+              line(2, "put("+i+", value);");
+              line(1, "}");
... 6 more
```

(1 more fix commit(s) with bug-fix lines in this window, not shown)

## commons-scxml

39 clean-buggy file-dates over 29 files; main branch `master`.

### commons-scxml #1: `src/main/java/org/apache/commons/scxml/model/If.java`

Prediction date 2013-07-01 (middle); label window 2013-07-01 to 2014-01-01; label = 1, label_clean = 1.

- **Fix commit** `6aa36d77b794` on 2013-12-04: SCXML-180: treat the cond expression result as false even when the result is null or non-boolean object, or ev
- **Bug ID**: SCXML-180 (Prevent NPEs for possible null value returned from Evaluator.eval* methods)
- (changed under its later name `src/main/java/org/apache/commons/scxml2/model/If.java`)
- **Hand-labelled bug-fix lines** (16):

```diff
+import org.apache.commons.scxml2.semantics.ErrorConstants;
-        execute = eval.evalCond(ctx, cond).booleanValue();
+        Boolean rslt = Boolean.FALSE;
+        try {
+            rslt = eval.evalCond(ctx, cond);
+            if (rslt == null) {
+                if (appLog.isDebugEnabled()) {
+                    appLog.debug("Treating as false because the cond expression was evaluated as null: '" + cond + "'");
+                }
+                rslt = Boolean.FALSE;
+            }
+        } catch (SCXMLExpressionException e) {
... 4 more
```

### commons-scxml #2: `src/main/java/org/apache/commons/scxml/semantics/TransitionTargetComparator.java`

Prediction date 2013-07-01 (middle); label window 2013-07-01 to 2014-01-01; label = 1, label_clean = 1.

- **Fix commit** `4df94c02a53b` on 2013-11-08: SCXML-160: fixing cast exception in case that the state machine has nested parallels
- **Bug ID**: SCXML-160 (Cast to State in TransitionTargetComparator)
- (changed under its later name `src/main/java/org/apache/commons/scxml2/semantics/TransitionTargetComparator.java`)
- **Hand-labelled bug-fix lines** (21):

```diff
-                for (TransitionTarget tt : lca.getChildren()) {
-                    State s = (State) tt;
-                    if (s == parent1) {
-                        return 1;
-                    } else if (s == parent2) {
-                        return -1;
+                Collection<TransitionTarget> children = null;
+                if (lca instanceof Parallel) {
+                    children = ((Parallel) lca).getChildren();
+                }
+                if (children != null) {
+                    for (TransitionTarget tt : children) {
... 9 more
```

### commons-scxml #3: `src/main/java/org/apache/commons/scxml/model/TransitionTarget.java`

Prediction date 2008-07-01 (oldest); label window 2008-07-01 to 2009-01-01; label = 1, label_clean = 1.

- **Fix commit** `3cafe820ce22` on 2008-11-18: Support for <transition> children for <parallel> states.
- **Bug ID**: SCXML-82 (transition-element as an child of parallel-element ignored)
- **Hand-labelled bug-fix lines** (40):

```diff
+import java.util.HashMap;
+import java.util.Map;
+    public final Map getTransitions() {
+        Map transitionsMap = new HashMap();
+        for (int i = 0; i < transitions.size(); i++) {
+            Transition transition = (Transition) transitions.get(i);
+            String event = transition.getEvent();
+            if (!transitionsMap.containsKey(event)) {
+                List eventTransitions = new ArrayList();
+                eventTransitions.add(transition);
+                transitionsMap.put(event, eventTransitions);
+            } else {
... 28 more
```

## commons-validator

25 clean-buggy file-dates over 16 files; main branch `master`.

### commons-validator #1: `src/share/org/apache/commons/validator/UrlValidator.java`

Prediction date 2006-07-01 (oldest); label window 2006-07-01 to 2007-01-01; label = 1, label_clean = 1.

- **Fix commit** `3d4da77caca0` on 2006-10-05: Fixing ArrayOutOfBoundsException bug reported in #VALIDATOR-202. This fix is pretty simple - 'Create an array 
- **Bug ID**: VALIDATOR-202 (URL Validator isValid method fails with java.lang.ArrayIndexOutOfBoundsException at org.ap)
- **Hand-labelled bug-fix lines** (9):

```diff
-            String[] domainSegment = new String[10];
+            char[] chars = hostIP.toCharArray();
+            int size = 1;
+            for(int i=0; i<chars.length; i++) {
+                if(chars[i] == '.') {
+                    size++;
+                }
+            }
+            String[] domainSegment = new String[size];
```

- **Fix commit** `c772b42fd6a4` on 2006-10-06: Adding _ and ; to the list of allowed characters within the path component of a URL. _ is definitely allowed a
- **Bug ID**: VALIDATOR-204 (isValid return false for a valid URL)
- **Hand-labelled bug-fix lines** (2):

```diff
-    private static final String PATH_PATTERN = "/^(/[-\\w:@&?=+,.!/~*'%$]*)?$/";
+    private static final String PATH_PATTERN = "/^(/[-\\w:@&?=+,.!/~*'%$_;]*)?$/";
```

### commons-validator #2: `src/main/java/org/apache/commons/validator/routines/UrlValidator.java`

Prediction date 2015-07-01 (middle); label window 2015-07-01 to 2016-01-01; label = 1, label_clean = 1.

- **Fix commit** `452c628c2146` on 2015-11-05: VALIDATOR-375 UrlValidator fails on IPv6 URL
- **Bug ID**: VALIDATOR-375 (UrlValidator fails on IPv6 URL)
- **Hand-labelled bug-fix lines** (31):

```diff
+    private static final String IPV6_REGEX = "[0-9a-fA-F:]+"; // do this as separate match because : could cause ambiguity with port prefix
-    private static final int PARSE_AUTHORITY_HOST_IP = 1;
+    private static final int PARSE_AUTHORITY_IPV6 = 1;
-    private static final int PARSE_AUTHORITY_PORT = 2;
+    private static final int PARSE_AUTHORITY_HOST_IP = 2;
+    private static final int PARSE_AUTHORITY_PORT = 3;
-        String hostLocation = authorityMatcher.group(PARSE_AUTHORITY_HOST_IP);
-        DomainValidator domainValidator = DomainValidator.getInstance(isOn(ALLOW_LOCAL_URLS));
-        if (!domainValidator.isValid(hostLocation)) {
-            InetAddressValidator inetAddressValidator =
-                InetAddressValidator.getInstance();
-            if (!inetAddressValidator.isValid(hostLocation)) {
... 19 more
```

(3 more fix commit(s) with bug-fix lines in this window, not shown)

### commons-validator #3: `src/main/java/org/apache/commons/validator/routines/CodeValidator.java`

Prediction date 2011-01-01 (oldest); label window 2011-01-01 to 2011-07-01; label = 1, label_clean = 1.

- **Fix commit** `ccb0bba48e88` on 2011-04-18: VALIDATOR-294 NPE in CodeValidator.validate(null) if RE is null but min or max are not -1
- **Bug ID**: VALIDATOR-294 (NPE in CodeValidator.validate(null) if RE is null but min or max are not -1)
- **Hand-labelled bug-fix lines** (7):

```diff
-        String code = (input == null ? null : input.trim());
-        if (code != null && code.length() == 0) {
+        if (input == null) {
+            return null;
+        }
+        String code = input.trim();
+        if (code.length() == 0) {
```

## commons-digester

23 clean-buggy file-dates over 22 files; main branch `master`.

### commons-digester #1: `core/src/main/java/org/apache/commons/digester3/annotations/rules/SetProperty.java`

Prediction date 2012-07-01 (middle); label window 2012-07-01 to 2013-01-01; label = 1, label_clean = 1.

- **Fix commit** `5b8a1da763d3` on 2012-11-06: [DIGESTER-174] Inner List Annotation has wrong @Target for most of the predefined annotation rules
- **Bug ID**: DIGESTER-174 (Inner List Annotation has wrong @Target for most of the predefined annotation rules)
- **Hand-labelled bug-fix lines** (2):

```diff
-    @Target( ElementType.TYPE )
+    @Target( ElementType.FIELD )
```

### commons-digester #2: `core/src/main/java/org/apache/commons/digester3/annotations/rules/CallMethod.java`

Prediction date 2012-07-01 (middle); label window 2012-07-01 to 2013-01-01; label = 1, label_clean = 1.

- **Fix commit** `5b8a1da763d3` on 2012-11-06: [DIGESTER-174] Inner List Annotation has wrong @Target for most of the predefined annotation rules
- **Bug ID**: DIGESTER-174 (Inner List Annotation has wrong @Target for most of the predefined annotation rules)
- **Hand-labelled bug-fix lines** (2):

```diff
-    @Target( ElementType.TYPE )
+    @Target( ElementType.METHOD )
```

### commons-digester #3: `core/src/main/java/org/apache/commons/digester3/Digester.java`

Prediction date 2012-07-01 (middle); label window 2012-07-01 to 2013-01-01; label = 1, label_clean = 1.

- **Fix commit** `cf0e5a5364d1` on 2012-12-21: [DIGESTER-175] Regression: DigesterTestCase#testPopNamedStackNotPushed expects EmptyStackException
- **Bug ID**: DIGESTER-175 (Regression: DigesterTestCase#testPopNamedStackNotPushed expects EmptyStackException)
- **Hand-labelled bug-fix lines** (15):

```diff
-        try
-        {
-            T popped = this.<T> npeSafeCast( namedStack.pop() );
-            if ( stackAction != null )
-            {
-                popped = stackAction.onPop( this, stackName, popped );
-            }
-            return popped;
-        }
-        catch ( EmptyStackException e )
-            log.warn( "Empty stack (returning null)" );
-            return ( null );
... 3 more
```
