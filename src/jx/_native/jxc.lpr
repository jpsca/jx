(* jxc: compile .jx components to Python functions.

  Usage: jxc [--autoescape=EXT,...] [--tags=NAME,...] [--pure=NAME,...] [--filters=NAME,...] [--output=DIR] [--only=FILE] FOLDER [FOLDER ...]

  Every `name.jx` under the folders becomes `name.py` next to it; dots in the
  name become `_` (`sitemap.xml.jx` -> `sitemap_xml.py`). Absolute imports
  (`{# import "components/x.jx" as X #}`) are resolved against the folders in
  the order given. Exit code 1 if any file failed to compile, 2 for bad
  arguments.

  `--autoescape` lists the extensions whose components escape what their
  `{{ }}` render: the one before `.jx`, or `jx` if there is none. The
  default is `html,jx,xml`; `--autoescape=` turns it off.

  `--tags` lists the custom tags: `{% name args %}body{% endname %}` calls
  the catalog's function for `name` with the body as a function, `caller`.

  `--pure` lists the globals that give the same result for the same
  arguments while the app runs (`url_for`): a call with constant arguments
  is made once, and one with arguments of the types str, int or None once
  per value, and remembered by the module.

  `--filters` lists every filter the catalog has, its own and the builtin
  ones: using a filter that is not in the list is an error. Without it, any
  filter name compiles, and a wrong one fails when the component renders.

  `--output` writes the modules to DIR instead of next to each .jx: those of
  a folder go to DIR/<the folder's name> (`-2`, `-3`... if two have the
  same name), in the same layout.

  `--only` compiles that file alone, one of the folders' .jx; the folders
  are still where its imports are looked for.

  `--parse=NAME` compiles nothing: it reads the source of one component from
  the standard input and writes its imports, its component tags and its
  error, if it has one, to the standard output (see jxinspect.pas). NAME is
  only how the file is called. `--tags` is the only other option it uses. *)
program jxc;

{$mode objfpc}{$H+}

uses
  {$ifdef windows}Windows,{$endif}
  SysUtils, Classes, jxerrors, jxutil, jxparser, jxcompiler, jxcomponent, jxinspect;

procedure Usage(const Msg: string = '');
begin
  if Msg <> '' then
    WriteLn(StdErr, 'jxc: ', Msg);
  WriteLn(StdErr, 'usage: jxc [--autoescape=EXT,...] [--tags=NAME,...] [--pure=NAME,...] [--filters=NAME,...] [--output=DIR] FOLDER [FOLDER ...]');
  WriteLn(StdErr, '       jxc --parse=NAME [--tags=NAME,...] < SOURCE');
  WriteLn(StdErr, '       jxc --version');
  WriteLn(StdErr, '  Compiles every .jx file under the folders to a sibling .py file.');
  WriteLn(StdErr, '  --autoescape: extensions (before .jx; `jx` if none) whose {{ }} are');
  WriteLn(StdErr, '  escaped. Default: html,jx,xml. Empty (`--autoescape=`) turns it off.');
  WriteLn(StdErr, '  --tags: custom block tags, `{% name ... %}...{% endname %}`.');
  WriteLn(StdErr, '  --pure: globals whose calls are made once per arguments, and remembered.');
  WriteLn(StdErr, '  --filters: every filter of the catalog; using another one is an error.');
  WriteLn(StdErr, '  --output: write the modules to DIR/<folder name>/ instead of next to each .jx.');
  WriteLn(StdErr, '  --only: compile FILE alone; the folders are still searched for its imports.');
  WriteLn(StdErr, '  --parse: write the imports, the component tags and the error of the');
  WriteLn(StdErr, '  source read from the standard input, and compile nothing.');
  Halt(2);
end;

procedure CollectJx(const Dir: string; Files: TStringList);
var
  SR: TSearchRec;
  Path: string;
begin
  if FindFirst(IncludeTrailingPathDelimiter(Dir) + '*', faAnyFile, SR) = 0 then
  begin
    repeat
      if (SR.Name = '.') or (SR.Name = '..') then
        Continue;
      Path := IncludeTrailingPathDelimiter(Dir) + SR.Name;
      if (SR.Attr and faDirectory) <> 0 then
        CollectJx(Path, Files)
      else if EndsWith(SR.Name, '.jx') then
        Files.Add(Path);
    until FindNext(SR) <> 0;
    FindClose(SR);
  end;
end;

{$ifdef windows}
(* On Windows the program works in UTF-8, as on the other systems: the names
   of the files, the arguments and what it writes. Windows would give and
   take all of them in the encoding of the system, which has no place for
   most characters. *)
function CommandLineToArgvW(CmdLine: PWideChar; Count: PLongInt): PPWideChar;
  stdcall; external 'shell32.dll';

var
  WideArgs: PPWideChar;
  WideArgCount: LongInt;

procedure UseUtf8;
begin
  SetMultiByteConversionCodePage(CP_UTF8);
  SetMultiByteFileSystemCodePage(CP_UTF8);
  SetMultiByteRTLFileSystemCodePage(CP_UTF8);
  SetTextCodePage(Output, CP_UTF8);
  SetTextCodePage(StdErr, CP_UTF8);
  WideArgCount := 0;
  WideArgs := CommandLineToArgvW(GetCommandLineW, @WideArgCount);
end;

function ArgCount: Integer;
begin
  Result := WideArgCount - 1;
end;

function ArgStr(i: Integer): string;
var
  Utf8: RawByteString;
begin
  Utf8 := UTF8Encode(UnicodeString(WideArgs[i]));
  SetCodePage(Utf8, CP_ACP, False);
  Result := Utf8;
end;
{$else}
function ArgCount: Integer;
begin
  Result := ParamCount;
end;

function ArgStr(i: Integer): string;
begin
  Result := ParamStr(i);
end;
{$endif}

(* Renames Tmp to Path, in the place of the file that is there, if any.
   Windows renames over a file only when asked to, and not while another
   process has it open, reading it or replacing it too: it is tried again
   for a second. *)
function ReplaceFile(const Tmp, Path: string): Boolean;
{$ifdef windows}
var
  WideTmp, WidePath: UnicodeString;
  Tries: Integer;
begin
  WideTmp := UnicodeString(Tmp);
  WidePath := UnicodeString(Path);
  for Tries := 1 to 100 do
  begin
    if MoveFileExW(PWideChar(WideTmp), PWideChar(WidePath), MOVEFILE_REPLACE_EXISTING) then
      Exit(True);
    Sleep(10);
  end;
  Result := False;
end;
{$else}
begin
  Result := RenameFile(Tmp, Path);
end;
{$endif}

(* Written to a temporary file and renamed over the module, so a process
   loading it, or another compiling the same folder at the same time (the
   workers of a server starting), never reads half a module. *)
procedure WriteText(const Path, Text: string);
var
  F: TFileStream;
  Tmp: string;
begin
  Tmp := Path + '.' + IntToStr(GetProcessID) + '.tmp';
  F := TFileStream.Create(Tmp, fmCreate);
  try
    if Text <> '' then
      F.WriteBuffer(Text[1], Length(Text));
  finally
    F.Free;
  end;
  if not ReplaceFile(Tmp, Path) then
  begin
    DeleteFile(Path);
    if not ReplaceFile(Tmp, Path) then
    begin
      DeleteFile(Tmp);
      raise EInOutError.Create('Cannot write ' + Path);
    end;
  end;
end;

(* Makes Dir and the folders it is in. Another process compiling the same
   components may be making them at the same time, and then making one of
   them fails: it is tried again. *)
procedure MakeFolders(const Dir: string);
var
  Tries: Integer;
begin
  for Tries := 1 to 20 do
    if ForceDirectories(Dir) or DirectoryExists(Dir) then
      Exit;
  raise EInOutError.Create('Cannot make the folder ' + Dir);
end;

function ReadStdin: string;
var
  Buf: array[0..65535] of Byte;
  N, Len: LongInt;
begin
  Result := '';
  Len := 0;
  repeat
    N := FileRead(StdInputHandle, Buf, SizeOf(Buf));
    if N > 0 then
    begin
      SetLength(Result, Len + N);
      Move(Buf[0], Result[Len + 1], N);
      Inc(Len, N);
    end;
  until N <= 0;
end;

(* `jxc --parse=NAME`: the structure of the source in the standard input *)
procedure RunParse(const Name: string; const Tags: TStringArray);
var
  Names: TStringList;
  i: Integer;
begin
  Names := TStringList.Create;
  try
    for i := 0 to High(Tags) do
      Names.Add(Tags[i]);
    Inspect(Name, ReadStdin, Names);
  finally
    Names.Free;
  end;
end;

(* Write the deferred errors of a file, each once: a component used twice
   is generated, and checked, twice. *)
procedure WriteDeferred;
var
  i: Integer;
  Seen: TStringList;
begin
  Seen := TStringList.Create;
  try
    for i := 0 to Deferred.Count - 1 do
      if Seen.IndexOf(Deferred[i]) < 0 then
      begin
        Seen.Add(Deferred[i]);
        WriteLn(StdErr, Deferred[i]);
      end;
  finally
    Seen.Free;
  end;
end;

(* `html, .JX,xml` -> [html, jx, xml]; an invalid extension is a usage error *)
function ParseExtensions(const List: string): TStringArray;
var
  Parts: TStringArray;
  i, j, N: Integer;
  Ext: string;
begin
  Result := nil;
  if List = '' then
    Exit;
  Parts := Split(List, ',');
  N := 0;
  for i := 0 to High(Parts) do
  begin
    Ext := LowerCase(Trim(Parts[i]));
    while StartsWith(Ext, '.') do
      Delete(Ext, 1, 1);
    if Ext = '' then
      Continue;
    for j := 1 to Length(Ext) do
      if not (Ext[j] in ['a'..'z', '0'..'9', '_', '-']) then
        Usage('invalid extension for --autoescape: ' + Ext);
    SetLength(Result, N + 1);
    Result[N] := Ext;
    Inc(N);
  end;
end;

(* `cache, other` -> [cache, other]; a name that cannot be a tag is a usage error *)
function ParseTags(const List: string): TStringArray;
var
  Parts: TStringArray;
  i, N: Integer;
  Name, Why: string;
begin
  Result := nil;
  if List = '' then
    Exit;
  Parts := Split(List, ',');
  N := 0;
  for i := 0 to High(Parts) do
  begin
    Name := Trim(Parts[i]);
    if Name = '' then
      Continue;
    Why := TagNameError(Name);
    if Why <> '' then
      Usage('`' + Name + '` cannot be a tag: ' + Why);
    SetLength(Result, N + 1);
    Result[N] := Name;
    Inc(N);
  end;
end;

(* `url_for, other` -> [url_for, other]; a name that cannot be a Python
   name is a usage error *)
function ParseNames(const List: string): TStringArray;
var
  Parts: TStringArray;
  i, N: Integer;
  Name: string;
begin
  Result := nil;
  if List = '' then
    Exit;
  Parts := Split(List, ',');
  N := 0;
  for i := 0 to High(Parts) do
  begin
    Name := Trim(Parts[i]);
    if Name = '' then
      Continue;
    if not IsPyIdentifier(Name) then
      Usage('`' + Name + '` cannot be a pure global: not a Python name');
    SetLength(Result, N + 1);
    Result[N] := Name;
    Inc(N);
  end;
end;

var
  Roots, Autoescape, Tags, Pure, Filters: TStringArray;
  NRoots: Integer;
  Files: TStringList;
  Outputs: TStringList;    (* output paths already claimed... *)
  OutputSrcs: TStringList; (* ...and the .jx file that claimed each *)
  Compiler: TCompiler;
  i, j, k, Failed, Written: Integer;
  Arg, OutPath, Code, Version, Output, Only, ParseName: string;
  ParseMode, HasFilters: Boolean;
  Comp: TComponent;
begin
  {$ifdef windows}
  UseUtf8;
  {$endif}
  if ArgCount < 1 then
    Usage;
  Autoescape := ParseExtensions('html,jx,xml');
  SetLength(Tags, 0);
  SetLength(Pure, 0);
  SetLength(Filters, 0);
  HasFilters := False;
  Output := '';
  Only := '';
  ParseName := '';
  ParseMode := False;
  SetLength(Roots, ArgCount);
  NRoots := 0;
  for i := 1 to ArgCount do
  begin
    Arg := ArgStr(i);
    if StartsWith(Arg, '--autoescape=') then
    begin
      Autoescape := ParseExtensions(Copy(Arg, Length('--autoescape=') + 1, MaxInt));
      Continue;
    end;
    if StartsWith(Arg, '--output=') then
    begin
      Output := Copy(Arg, Length('--output=') + 1, MaxInt);
      if Output = '' then
        Usage('--output needs a folder');
      Continue;
    end;
    if StartsWith(Arg, '--only=') then
    begin
      Only := ExpandFileName(Copy(Arg, Length('--only=') + 1, MaxInt));
      Continue;
    end;
    if StartsWith(Arg, '--parse=') then
    begin
      ParseName := Copy(Arg, Length('--parse=') + 1, MaxInt);
      ParseMode := True;
      Continue;
    end;
    if StartsWith(Arg, '--tags=') then
    begin
      Tags := ParseTags(Copy(Arg, Length('--tags=') + 1, MaxInt));
      Continue;
    end;
    if StartsWith(Arg, '--filters=') then
    begin
      Filters := Split(Copy(Arg, Length('--filters=') + 1, MaxInt), ',');
      HasFilters := True;
      Continue;
    end;
    if StartsWith(Arg, '--pure=') then
    begin
      Pure := ParseNames(Copy(Arg, Length('--pure=') + 1, MaxInt));
      Continue;
    end;
    if (Arg = '-h') or (Arg = '--help') then
      Usage;
    if Arg = '--version' then
    begin
      (* the runtime reads the format to refuse a binary that generates
         modules it cannot load *)
      Version := CompilerVersion; (* a variable: the constant may be empty *)
      if Version = '' then
        Version := 'unknown';
      WriteLn('jxc ', Version, ' (module format ', ModuleFormat, ')');
      Halt(0);
    end;
    if StartsWith(Arg, '-') then
      Usage('unknown option ' + Arg);
    if not DirectoryExists(Arg) then
    begin
      WriteLn(StdErr, 'jxc: not a folder: ', Arg);
      Halt(2);
    end;
    Roots[NRoots] := IncludeTrailingPathDelimiter(ExpandFileName(Arg));
    Inc(NRoots);
  end;
  SetLength(Roots, NRoots);
  if ParseMode then
  begin
    if ParseName = '' then
      Usage('--parse needs a name');
    RunParse(ParseName, Tags);
    Exit;
  end;
  if NRoots = 0 then
    Usage('no folders given');

  Failed := 0;
  Written := 0;
  Compiler := TCompiler.Create(Roots, Autoescape, Tags, Pure, Output);
  if HasFilters then
    Compiler.SetFilters(Filters);
  Files := TStringList.Create;
  Outputs := TStringList.Create;
  OutputSrcs := TStringList.Create;
  try
    for i := 0 to High(Roots) do
    begin
      Files.Clear;
      CollectJx(Roots[i], Files);
      Files.Sort;
      for j := 0 to Files.Count - 1 do
      begin
        if (Only <> '') and (Files[j] <> Only) then
          Continue;
        OutPath := Compiler.ModulePath(Files[j], i);
        Deferred.Clear;
        try
          k := Outputs.IndexOf(OutPath);
          if k >= 0 then
            raise ECompileError.Create(Files[j], 1, 1, 'Output ' +
              ExtractFileName(OutPath) + ' would overwrite the one compiled from ' +
              OutputSrcs[k]);
          Outputs.Add(OutPath);
          OutputSrcs.Add(Files[j]);
          Comp := Compiler.Load(Files[j], i);
          Code := Compiler.CompileModule(Comp, OutPath);
          if Deferred.Count > 0 then
          begin
            WriteDeferred;
            Inc(Failed);
            Continue;
          end;
          MakeFolders(ExtractFilePath(OutPath));
          WriteText(OutPath, Code);
          Inc(Written);
        except
          on E: ECompileError do
          begin
            WriteDeferred;
            WriteLn(StdErr, E.Format);
            Inc(Failed);
          end;
          on E: Exception do
          begin
            WriteDeferred;
            WriteLn(StdErr, Files[j], ': ', E.ClassName, ': ', E.Message);
            Inc(Failed);
          end;
        end;
      end;
    end;
  finally
    Files.Free;
    Outputs.Free;
    OutputSrcs.Free;
    Compiler.Free;
  end;
  WriteLn(StdErr, 'jxc: ', Written, ' file(s) written, ', Failed, ' failed');
  (* not Halt(1): the program has to end normally so its strings are freed *)
  if Failed > 0 then
    ExitCode := 1;
end.
