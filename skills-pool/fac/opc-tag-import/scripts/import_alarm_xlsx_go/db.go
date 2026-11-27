package main

import (
	"bytes"
	"context"
	"fmt"
	"os/exec"
	"regexp"
	"strconv"
	"strings"
	"time"
)

const defaultDBCommand = `ssh ems.ht "docker exec -i data-hub.db psql -U postgres -d datahub -At -F '|'"`

var ansiRe = regexp.MustCompile("\x1b\\[[0-9;?]*[ -/]*[@-~]")

type DBClient struct {
	Cmd     string
	Timeout time.Duration
}

func NewDBClient(cmd string) *DBClient {
	if strings.TrimSpace(cmd) == "" {
		cmd = defaultDBCommand
	}
	return &DBClient{Cmd: cmd, Timeout: 60 * time.Second}
}

func (db *DBClient) run(sql string) ([]string, error) {
	ctx, cancel := context.WithTimeout(context.Background(), db.Timeout)
	defer cancel()

	c := exec.CommandContext(ctx, "sh", "-c", db.Cmd)
	c.Stdin = strings.NewReader(sql)
	var stdout, stderr bytes.Buffer
	c.Stdout = &stdout
	c.Stderr = &stderr

	err := c.Run()
	if ctx.Err() == context.DeadlineExceeded {
		return nil, fmt.Errorf("数据库查询超时（%s）\n命令: %s\n可移除 --check-db 使用默认离线模式（配合 --server-map / --server-id）", db.Timeout, db.Cmd)
	}
	if err != nil {
		return nil, fmt.Errorf("数据库查询失败: %v\n命令: %s\nstderr: %s\n可移除 --check-db 使用默认离线模式（配合 --server-map / --server-id）",
			err, db.Cmd, strings.TrimSpace(sanitize(stderr.String())))
	}

	var lines []string
	for _, line := range strings.Split(stdout.String(), "\n") {
		line = strings.TrimSpace(sanitize(line))
		if line == "" {
			continue
		}
		lines = append(lines, line)
	}
	return lines, nil
}

func sanitize(s string) string {
	s = ansiRe.ReplaceAllString(s, "")
	s = strings.ReplaceAll(s, "\r", "")
	return strings.Map(func(r rune) rune {
		if r == '\n' || r == '\t' {
			return r
		}
		if r < 32 {
			return -1
		}
		return r
	}, s)
}

func (db *DBClient) Servers() ([]Server, error) {
	sql := `SELECT s.id, s.name, s.status, COALESCE(MAX(t."order"), 0)
FROM server s LEFT JOIN tag t ON t.server = s.id
GROUP BY s.id, s.name, s.status
ORDER BY s.id;`
	lines, err := db.run(sql)
	if err != nil {
		return nil, err
	}
	servers := make([]Server, 0, len(lines))
	var malformed []string
	for _, line := range lines {
		if !strings.Contains(line, "|") {
			malformed = append(malformed, line)
			continue
		}
		parts := strings.SplitN(line, "|", 4)
		if len(parts) != 4 {
			malformed = append(malformed, line)
			continue
		}
		id, err1 := strconv.Atoi(strings.TrimSpace(parts[0]))
		status, err2 := strconv.Atoi(strings.TrimSpace(parts[2]))
		maxOrder, err3 := strconv.ParseInt(strings.TrimSpace(parts[3]), 10, 64)
		if err1 != nil || err2 != nil || err3 != nil {
			malformed = append(malformed, line)
			continue
		}
		servers = append(servers, Server{ID: id, Name: strings.TrimSpace(parts[1]), Status: status, MaxOrder: maxOrder})
	}
	if len(malformed) > 0 {
		return nil, fmt.Errorf("数据库返回的 server 表数据格式异常:\n%s", strings.Join(malformed, "\n"))
	}
	if len(servers) == 0 {
		return nil, fmt.Errorf("数据库 server 表为空（或当前用户无权读取 public.server）")
	}
	return servers, nil
}

func (db *DBClient) TagRecords(ids, addrs []string) ([]TagRecord, error) {
	const chunkSize = 400
	seen := make(map[string]bool)
	var out []TagRecord

	for start := 0; start < len(ids) || start < len(addrs); start += chunkSize {
		var idChunk, addrChunk []string
		if start < len(ids) {
			end := start + chunkSize
			if end > len(ids) {
				end = len(ids)
			}
			idChunk = ids[start:end]
		}
		if start < len(addrs) {
			end := start + chunkSize
			if end > len(addrs) {
				end = len(addrs)
			}
			addrChunk = addrs[start:end]
		}
		var conds []string
		if len(idChunk) > 0 {
			conds = append(conds, "id IN ("+quoteList(idChunk)+")")
		}
		if len(addrChunk) > 0 {
			conds = append(conds, "address IN ("+quoteList(addrChunk)+")")
		}
		if len(conds) == 0 {
			continue
		}
		sql := `SELECT id, address, server, "order" FROM tag WHERE ` + strings.Join(conds, " OR ") + `;`
		lines, err := db.run(sql)
		if err != nil {
			return nil, err
		}
		for _, line := range lines {
			if !strings.Contains(line, "|") {
				continue
			}
			parts := strings.SplitN(line, "|", 4)
			if len(parts) != 4 {
				continue
			}
			srv, _ := strconv.Atoi(strings.TrimSpace(parts[2]))
			ord, _ := strconv.ParseInt(strings.TrimSpace(parts[3]), 10, 64)
			key := parts[0] + "\x00" + parts[1]
			if seen[key] {
				continue
			}
			seen[key] = true
			out = append(out, TagRecord{
				ID:      strings.TrimSpace(parts[0]),
				Address: strings.TrimSpace(parts[1]),
				Server:  srv,
				Order:   ord,
			})
		}
	}
	return out, nil
}

func quoteList(values []string) string {
	parts := make([]string, len(values))
	for i, v := range values {
		parts[i] = "'" + strings.ReplaceAll(v, "'", "''") + "'"
	}
	return strings.Join(parts, ",")
}
