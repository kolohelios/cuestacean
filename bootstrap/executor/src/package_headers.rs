//! Bounded declaration admission, independent of expression parsing and I/O.
//!
//! Only ASCII regular names, canonical simple paths, plain quoted strings and
//! line-comment trivia are admitted. This is not a general CUE module parser.
//! Source bodies are returned by byte offset, never tokenized or rewritten.
use std::borrow::Cow;
use std::collections::BTreeSet;
use std::fmt;

pub const MAX_HEADER_BYTES: usize = 64 * 1024;
pub const MAX_IMPORTS: usize = 256;

// Native admission ceiling, independent of the Go verification pin.
const MAX_MODULE_LANGUAGE: (u32, u32, u32) = (0, 16, 1);

#[derive(Debug, PartialEq, Eq)]
pub struct Module {
    pub path: String,
    pub major: u32,
    pub language: String,
}

#[derive(Debug, PartialEq, Eq)]
pub struct Header {
    pub package: String,
    pub imports: Vec<Import>,
    pub body_offset: usize,
}

#[derive(Debug, PartialEq, Eq)]
pub struct Import {
    pub alias: String,
    pub path: String,
}

#[derive(Debug, PartialEq, Eq)]
pub struct Error {
    offset: usize,
    message: Cow<'static, str>,
}

impl fmt::Display for Error {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(
            f,
            "package declaration at byte {}: {}",
            self.offset, self.message
        )
    }
}
impl std::error::Error for Error {}

struct Cursor<'a> {
    source: &'a str,
    offset: usize,
}

impl<'a> Cursor<'a> {
    fn new(source: &'a str) -> Self {
        Self { source, offset: 0 }
    }

    fn error(&self, message: impl Into<Cow<'static, str>>) -> Error {
        Error {
            offset: self.offset,
            message: message.into(),
        }
    }

    fn rest(&self) -> &[u8] {
        &self.source.as_bytes()[self.offset..]
    }

    fn peek(&self) -> Option<u8> {
        self.rest().first().copied()
    }

    fn advance(&mut self) -> Result<(), Error> {
        if self.offset == MAX_HEADER_BYTES {
            return Err(self.error("header byte limit exceeded"));
        }
        self.offset += 1;
        Ok(())
    }

    fn take(&mut self, byte: u8) -> Result<(), Error> {
        if self.peek() != Some(byte) {
            return Err(self.error("unexpected declaration syntax"));
        }
        self.advance()
    }

    // The bool records an LF, including one ending a comment. CR alone does
    // not end comments and is not a declaration separator.
    fn trivia(&mut self) -> Result<bool, Error> {
        let mut newline = false;
        loop {
            match self.peek() {
                Some(b' ' | b'\t' | b'\r' | b'\n') => {
                    newline |= self.peek() == Some(b'\n');
                    self.advance()?;
                }
                Some(b'/') if self.rest().starts_with(b"//") => {
                    self.advance()?;
                    self.advance()?;
                    while let Some(byte) = self.peek() {
                        if byte == b'\n' {
                            break;
                        }
                        if byte == 0 || self.rest().starts_with(b"\xef\xbb\xbf") {
                            return Err(self.error("NUL or BOM in comment"));
                        }
                        self.advance()?;
                    }
                }
                _ => return Ok(newline),
            }
        }
    }

    // Constant-size lookahead only: never scan an identifier in the body.
    fn keyword(&self, word: &[u8]) -> bool {
        self.rest().starts_with(word)
            && !self
                .rest()
                .get(word.len())
                .is_some_and(|b| b.is_ascii_alphanumeric() || *b == b'_' || *b >= 0x80)
    }

    fn name(&mut self) -> Result<&'a str, Error> {
        let start = self.offset;
        if !self.peek().is_some_and(|b| b.is_ascii_alphabetic()) {
            return Err(self.error("expected regular ASCII name"));
        }
        while self
            .peek()
            .is_some_and(|b| b.is_ascii_alphanumeric() || b == b'_')
        {
            self.advance()?;
        }
        let name = &self.source[start..self.offset];
        if !valid_name(name) {
            return Err(self.error("reserved name"));
        }
        Ok(name)
    }

    fn quoted(&mut self) -> Result<&'a str, Error> {
        self.take(b'"')?;
        let start = self.offset;
        loop {
            match self.peek() {
                Some(b'"') => {
                    let end = self.offset;
                    self.advance()?;
                    return Ok(&self.source[start..end]);
                }
                Some(b'!'..=b'~') if self.peek() != Some(b'\\') => self.advance()?,
                _ => return Err(self.error("expected plain quoted ASCII string")),
            }
        }
    }

    fn colon(&mut self) -> Result<(), Error> {
        self.trivia()?;
        self.take(b':')?;
        self.trivia()?;
        Ok(())
    }

    fn declaration_end(&mut self) -> Result<(), Error> {
        if !self.trivia()? && self.peek().is_some() {
            return Err(self.error("expected LF after declaration"));
        }
        Ok(())
    }
}

fn valid_name(name: &str) -> bool {
    let bytes = name.as_bytes();
    bytes.first().is_some_and(u8::is_ascii_alphabetic)
        && bytes
            .iter()
            .all(|b| b.is_ascii_alphanumeric() || *b == b'_')
        && !matches!(
            name,
            "package" | "import" | "for" | "if" | "in" | "let" | "true" | "false" | "null"
        )
}

fn valid_path(path: &str) -> bool {
    path.split('/').all(|part| {
        let bytes = part.as_bytes();
        bytes.first().is_some_and(u8::is_ascii_alphanumeric)
            && bytes.last().is_some_and(u8::is_ascii_alphanumeric)
            && bytes
                .iter()
                .all(|b| b.is_ascii_alphanumeric() || matches!(b, b'.' | b'_' | b'-'))
    })
}

fn decimal(value: &str) -> Option<u32> {
    if value.is_empty()
        || (value.len() > 1 && value.starts_with('0'))
        || !value.bytes().all(|b| b.is_ascii_digit())
    {
        return None;
    }
    value.parse().ok()
}

fn language_version(value: &str) -> Option<(u32, u32, u32)> {
    let mut parts = value.strip_prefix('v')?.split('.');
    let version = (
        decimal(parts.next()?)?,
        decimal(parts.next()?)?,
        decimal(parts.next()?)?,
    );
    parts.next().is_none().then_some(version)
}

/// Admit exactly module and language metadata, in either order. Decimal
/// components must be canonical u32s; a domain-qualified path without a major
/// is v0. Language is `vX.Y.Z` and may use
/// `language: version: "..."` or `language: {version: "..."}`. Fields require
/// LF or comma separators. No additional fields or outer braces are admitted.
/// The entire source, including trivia, is limited to MAX_HEADER_BYTES.
pub fn parse_module(source: &str) -> Result<Module, Error> {
    let mut c = Cursor::new(source);
    if source.len() > MAX_HEADER_BYTES {
        return Err(c.error("module byte limit exceeded"));
    }
    let mut module = None;
    let mut language = None;
    c.trivia()?;
    while c.peek().is_some() {
        let field = c.name()?;
        c.colon()?;
        match field {
            "module" if module.is_none() => {
                let value = c.quoted()?;
                let (path, major) = if let Some((path, major)) = value.rsplit_once("@v") {
                    let major = decimal(major).ok_or_else(|| c.error("invalid module major"))?;
                    (path, major)
                } else {
                    let domain = value.split('/').next().unwrap_or_default();
                    if !domain.contains('.') {
                        return Err(c.error("unversioned module requires a domain-qualified path"));
                    }
                    (value, 0)
                };
                if !valid_path(path) {
                    return Err(c.error("invalid canonical module path"));
                }
                module = Some((path.to_owned(), major));
            }
            "language" if language.is_none() => {
                let braced = c.peek() == Some(b'{');
                if braced {
                    c.advance()?;
                    c.trivia()?;
                }
                if c.name()? != "version" {
                    return Err(c.error("expected language version field"));
                }
                c.colon()?;
                let value = c.quoted()?;
                let version = language_version(value)
                    .ok_or_else(|| c.error("expected canonical language vX.Y.Z"))?;
                language = Some((value, version));
                if braced {
                    c.trivia()?;
                    if c.peek() == Some(b',') {
                        c.advance()?;
                        c.trivia()?;
                    }
                    c.take(b'}')?;
                }
            }
            _ => return Err(c.error("unknown or duplicate module field")),
        }
        let newline = c.trivia()?;
        if c.peek() == Some(b',') {
            c.advance()?;
            c.trivia()?;
        } else if c.peek().is_some() && !newline {
            return Err(c.error("expected LF or comma between module fields"));
        }
    }
    let (path, major) = module.ok_or_else(|| c.error("missing module field"))?;
    let (language, version) = language.ok_or_else(|| c.error("missing language field"))?;
    if version > MAX_MODULE_LANGUAGE {
        let (major, minor, patch) = MAX_MODULE_LANGUAGE;
        return Err(c.error(format!(
            "unsupported module language version {language}; maximum supported is v{major}.{minor}.{patch}"
        )));
    }
    Ok(Module {
        path,
        major,
        language: language.to_owned(),
    })
}

fn import_spec(
    c: &mut Cursor<'_>,
    imports: &mut Vec<Import>,
    aliases: &mut BTreeSet<String>,
) -> Result<(), Error> {
    if imports.len() == MAX_IMPORTS {
        return Err(c.error("import count limit exceeded"));
    }
    let explicit = if c.peek() == Some(b'"') {
        None
    } else {
        let alias = c.name()?;
        let end = c.offset;
        c.trivia()?;
        if c.offset == end {
            return Err(c.error("expected trivia between alias and path"));
        }
        Some(alias)
    };
    let path = c.quoted()?;
    if !valid_path(path) {
        return Err(c.error("invalid canonical import path"));
    }
    let alias = explicit.unwrap_or_else(|| path.rsplit('/').next().unwrap_or(""));
    if !valid_name(alias) {
        return Err(c.error("import path requires explicit regular alias"));
    }
    if !aliases.insert(alias.to_owned()) {
        return Err(c.error("duplicate import alias"));
    }
    imports.push(Import {
        alias: alias.to_owned(),
        path: path.to_owned(),
    });
    Ok(())
}

fn package_clause<'a>(c: &mut Cursor<'a>) -> Result<&'a str, Error> {
    c.trivia()?;
    if !c.keyword(b"package") {
        return Err(c.error("expected package declaration"));
    }
    for _ in 0..b"package".len() {
        c.advance()?;
    }
    let start = c.offset;
    c.trivia()?;
    if c.offset == start {
        return Err(c.error("expected trivia after package keyword"));
    }
    let package = c.name()?;
    c.declaration_end()?;
    Ok(package)
}

/// Classify a potential ancestor file without parsing its imports or body.
pub(crate) fn ancestor_package_name(source: &str) -> Result<Option<&str>, Error> {
    let mut c = Cursor::new(source);
    c.trivia()?;
    if c.rest().starts_with(b"package") {
        return package_clause(&mut c).map(Some);
    }
    // An identifier other than `package` in the first token position cannot
    // introduce a package clause. Don't skip leading attributes or try to
    // recover from an unrecognized prefix: either could conceal membership.
    if c.peek().is_none() || c.peek().is_some_and(|byte| byte.is_ascii_alphabetic()) {
        return Ok(None);
    }
    Err(c.error("unsupported ancestor package prefix"))
}

/// Parse a required package and zero or more single/grouped import declarations.
/// Declarations end at LF or EOF; grouped specs use LF or commas. Comments are
/// `//` only. Effective aliases must be unique across the file. At most
/// MAX_IMPORTS imports and MAX_HEADER_BYTES consumed prefix bytes are admitted.
///
/// `body_offset` points to the first nontrivia byte after these declarations,
/// or source.len(). The remaining source is completely opaque, with no body
/// validation, size limit, declaration search or expression preprocessing.
pub fn parse_header(source: &str) -> Result<Header, Error> {
    let mut c = Cursor::new(source);
    let package = package_clause(&mut c)?.to_owned();
    let mut imports = Vec::new();
    let mut aliases = BTreeSet::new();
    loop {
        if c.keyword(b"package") {
            return Err(c.error("duplicate package declaration"));
        }
        if !c.keyword(b"import") {
            return Ok(Header {
                package,
                imports,
                body_offset: c.offset,
            });
        }
        for _ in 0..b"import".len() {
            c.advance()?;
        }
        let start = c.offset;
        c.trivia()?;
        if c.peek() == Some(b'(') {
            c.advance()?;
            c.trivia()?;
            while c.peek() != Some(b')') {
                import_spec(&mut c, &mut imports, &mut aliases)?;
                let newline = c.trivia()?;
                if c.peek() == Some(b',') {
                    c.advance()?;
                    c.trivia()?;
                } else if c.peek() != Some(b')') && !newline {
                    return Err(c.error("expected LF or comma between import specs"));
                }
            }
            c.take(b')')?;
        } else {
            if c.offset == start {
                return Err(c.error("expected trivia after import keyword"));
            }
            import_spec(&mut c, &mut imports, &mut aliases)?;
        }
        c.declaration_end()?;
    }
}
