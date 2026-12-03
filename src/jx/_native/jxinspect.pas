(* jxc: the structure of one component, for the tools (`jx parse`).

  Writes to the standard output one line for each import of the header, for
  each component tag, and for the error if the file does not parse, with
  their fields separated by tabs. The offsets are 0-based and in bytes; an
  end is the offset after the last byte.

    import <start> <path start> <path end> <alias start> <alias end> <alias>
    tag    <start> <end> <line> <name>
    error  <line> <column> <message>

  The line and the column of an error are 1-based. The imports are those
  of the header even when the file has an error after them; the offsets of
  an alias that is not written (`{# import "card.jx" #}`) are -1; the tags are
  only written when it has none. A tag is the opening one: `<Card ...>` or
  `<Card ... />`. *)
unit jxinspect;

{$mode objfpc}{$H+}

interface

uses
  SysUtils, Classes, jxerrors, jxlexer, jxparser;

(* Tags: the names of the custom tags, or nil. *)
procedure Inspect(const FileName, Src: string; Tags: TStrings);

implementation

procedure Inspect(const FileName, Src: string; Tags: TStrings);
var
  Toks: TTokenArray;
  ErrLine, ErrCol, ErrPos, i, Line, Col, AliasEnd: Integer;
  ErrMsg: string;
  D: TImportDecl;
  Found: TStringList;
  Doc: TDocument;
begin
  Toks := LexPartial(FileName, Src, ErrLine, ErrCol, ErrMsg);
  Found := TStringList.Create;
  try
    for i := 0 to High(Toks) do
      case Toks[i].Kind of
        tkDecl:
          if (Toks[i].Name = 'import') and (ParseImport(Toks[i], D, ErrPos) = '') then
          begin
            AliasEnd := -1;
            if D.AliasPos > 0 then
              AliasEnd := D.AliasPos - 1 + Length(D.Alias);
            WriteLn('import'#9, D.Pos - 1, #9, D.PathPos - 1, #9,
              D.PathPos - 1 + Length(D.Path), #9, D.AliasPos - 1, #9,
              AliasEnd, #9, D.Alias);
          end;
        tkTagOpen:
          begin
            OffsetToLineCol(Src, Toks[i].Pos, Line, Col);
            Found.Add(Format('tag'#9'%d'#9'%d'#9'%d'#9'%s',
              [Toks[i].Pos - 1, Toks[i].EndPos - 1, Line, Toks[i].Name]));
          end;
      end;
    if ErrMsg = '' then
      try
        Doc := ParseDocument(FileName, Src, Tags);
        Doc.Free;
      except
        on E: ECompileError do
        begin
          ErrLine := E.Line;
          ErrCol := E.Col;
          ErrMsg := E.Message;
        end;
      end;
    if ErrMsg = '' then
      for i := 0 to Found.Count - 1 do
        WriteLn(Found[i])
    else
      WriteLn('error'#9, ErrLine, #9, ErrCol, #9, ErrMsg);
  finally
    Found.Free;
  end;
end;

end.
