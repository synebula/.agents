package main

import (
	"bytes"
	"encoding/json"
	"flag"
	"fmt"
	"io"
	"net/http"
	"os"
	"os/exec"
	"path/filepath"
	"regexp"
	"strconv"
	"strings"
	"time"
)

type TagInfo struct {
	Name   string `json:"name"`
	Commit struct {
		SHA string `json:"sha"`
	} `json:"commit"`
}

type CreateReleaseReq struct {
	TagName         string `json:"tag_name"`
	TargetCommitish string `json:"target_commitish"`
	Name            string `json:"name"`
	Body            string `json:"body"`
	Draft           bool   `json:"draft"`
	Prerelease      bool   `json:"prerelease"`
}

type ReleaseResp struct {
	ID        int64     `json:"id"`
	TagName   string    `json:"tag_name"`
	Name      string    `json:"name"`
	HTMLURL   string    `json:"html_url"`
	CreatedAt time.Time `json:"created_at"`
	Message   string    `json:"message,omitempty"`
}

func main() {
	var (
		tokenFlag     = flag.String("token", "", "Gitea API Token (or GITEA_TOKEN env)")
		tokenFileFlag = flag.String("token-file", "", "Path to Gitea token file (or GITEA_TOKEN_FILE env; default ~/.config/gitea/token)")
		hostFlag      = flag.String("host", "", "Gitea base URL (e.g. http://hub.xzdcbj.com.cn)")
		ownerFlag     = flag.String("owner", "", "Repository owner (e.g. facility)")
		repoFlag      = flag.String("repo", "", "Repository name (e.g. data-hub)")
		bumpFlag      = flag.String("bump", "minor", "Bump strategy: minor (中间加一), patch (末位加一), major (首位加一)")
		tagFlag       = flag.String("tag", "", "Explicit tag name (e.g. v1.3.0), overrides -bump")
		msgFlag       = flag.String("msg", "", "Release message / notes (e.g. 梳理tag字段结构)")
		titleFlag     = flag.String("title", "", "Release title (default same as msg or tag)")
		branchFlag    = flag.String("branch", "master", "Target branch or commitish")
		remoteFlag    = flag.String("remote", "origin", "Git remote used for auto-detection and local tag fetch")
		dirFlag       = flag.String("dir", ".", "Local repo directory")
		dryRunFlag    = flag.Bool("dry-run", false, "Dry run mode (do not call create API)")
		fetchFlag     = flag.Bool("fetch", true, "Fetch created tag locally after release")
	)
	flag.Parse()

	token, tokenSource := resolveToken(*tokenFlag, *tokenFileFlag)
	if token == "" && !*dryRunFlag {
		fmt.Fprintf(os.Stderr, "Error: Gitea token is required via -token, GITEA_TOKEN, -token-file, or GITEA_TOKEN_FILE (default ~/.config/gitea/token)\n")
		os.Exit(1)
	}
	if token != "" && tokenSource != "flag" && tokenSource != "GITEA_TOKEN" {
		fmt.Printf("Using Gitea token from %s\n", tokenSource)
	}

	owner := *ownerFlag
	repo := *repoFlag
	host := *hostFlag
	if host == "" {
		host = os.Getenv("GITEA_HOST")
	}

	// Try auto-detecting from git remote if any is missing
	if owner == "" || repo == "" || host == "" {
		detectedHost, detectedOwner, detectedRepo, err := detectGitRemote(*dirFlag, *remoteFlag)
		if err == nil {
			if host == "" {
				host = detectedHost
			}
			if owner == "" {
				owner = detectedOwner
			}
			if repo == "" {
				repo = detectedRepo
			}
		}
	}

	if host == "" {
		host = "http://hub.xzdcbj.com.cn"
	}
	if !strings.HasPrefix(host, "http://") && !strings.HasPrefix(host, "https://") {
		host = "http://" + host
	}
	host = strings.TrimRight(host, "/")

	if owner == "" || repo == "" {
		fmt.Fprintf(os.Stderr, "Error: repository owner and repo name must be specified or detected from git remote\n")
		os.Exit(1)
	}

	targetTag := *tagFlag
	if targetTag == "" {
		// Fetch latest tag from Gitea
		latestTag, err := getLatestTag(host, owner, repo, token)
		if err != nil {
			fmt.Printf("Warning: failed to query latest tag (%v), checking local git tags...\n", err)
			latestTag = getLocalLatestTag(*dirFlag)
		}

		if latestTag == "" {
			targetTag = "v1.0.0"
		} else {
			nextTag, err := bumpVersion(latestTag, *bumpFlag)
			if err != nil {
				fmt.Fprintf(os.Stderr, "Error: cannot bump version from '%s': %v\n", latestTag, err)
				os.Exit(1)
			}
			fmt.Printf("Latest tag: %s -> New tag (%s bump): %s\n", latestTag, *bumpFlag, nextTag)
			targetTag = nextTag
		}
	}

	title := *titleFlag
	if title == "" {
		if *msgFlag != "" {
			title = *msgFlag
		} else {
			title = targetTag
		}
	}
	body := *msgFlag
	if body == "" {
		body = title
	}

	fmt.Printf("Target Repository: %s/%s\n", owner, repo)
	fmt.Printf("Target Host:       %s\n", host)
	fmt.Printf("Branch/Commitish:  %s\n", *branchFlag)
	fmt.Printf("Tag Name:          %s\n", targetTag)
	fmt.Printf("Release Title:     %s\n", title)
	fmt.Printf("Release Body:      %s\n", body)

	if *dryRunFlag {
		fmt.Println("[Dry Run] Skipped release creation.")
		return
	}

	rel, err := createRelease(host, owner, repo, token, CreateReleaseReq{
		TagName:         targetTag,
		TargetCommitish: *branchFlag,
		Name:            title,
		Body:            body,
		Draft:           false,
		Prerelease:      false,
	})
	if err != nil {
		fmt.Fprintf(os.Stderr, "Error creating release: %v\n", err)
		os.Exit(1)
	}

	fmt.Println("--------------------------------------------------")
	fmt.Printf("Successfully created release #%d!\n", rel.ID)
	fmt.Printf("Tag:     %s\n", rel.TagName)
	fmt.Printf("Name:    %s\n", rel.Name)
	fmt.Printf("URL:     %s\n", rel.HTMLURL)
	fmt.Println("--------------------------------------------------")

	if *fetchFlag {
		fmt.Printf("Fetching tag %s locally...\n", targetTag)
		cmd := exec.Command("git", "-C", *dirFlag, "fetch", *remoteFlag, "tag", targetTag)
		_ = cmd.Run()
	}
}

func defaultTokenPath() string {
	home, err := os.UserHomeDir()
	if err != nil {
		return ""
	}
	return filepath.Join(home, ".config", "gitea", "token")
}

func resolveToken(flagToken, flagTokenFile string) (token, source string) {
	if flagToken != "" {
		return flagToken, "flag"
	}
	if envToken := os.Getenv("GITEA_TOKEN"); envToken != "" {
		return envToken, "GITEA_TOKEN"
	}

	tokenPath := flagTokenFile
	if tokenPath == "" {
		tokenPath = os.Getenv("GITEA_TOKEN_FILE")
	}
	if tokenPath == "" {
		tokenPath = defaultTokenPath()
	}
	if tokenPath == "" {
		return "", ""
	}

	data, err := os.ReadFile(tokenPath)
	if err != nil {
		if !os.IsNotExist(err) {
			fmt.Fprintf(os.Stderr, "Warning: cannot read token file %s: %v\n", tokenPath, err)
		}
		return "", ""
	}
	if fi, err := os.Stat(tokenPath); err == nil && fi.Mode().Perm()&0077 != 0 {
		fmt.Fprintf(os.Stderr, "Warning: token file %s permissions are %04o; recommend chmod 600\n", tokenPath, fi.Mode().Perm())
	}
	return strings.TrimSpace(string(data)), tokenPath
}

func detectGitRemote(dir, remote string) (host, owner, repo string, err error) {
	cmd := exec.Command("git", "-C", dir, "remote", "get-url", remote)
	out, err := cmd.Output()
	if err != nil {
		return "", "", "", err
	}
	raw := strings.TrimSpace(string(out))

	// Patterns:
	// 1. git@hub.xzdcbj.com.cn:facility/data-hub.git
	// 2. hub.xzdcbj.com.cn:facility/data-hub.git
	// 3. http(s)://hub.xzdcbj.com.cn/facility/data-hub.git
	if strings.HasPrefix(raw, "http://") || strings.HasPrefix(raw, "https://") {
		parts := strings.Split(raw, "/")
		if len(parts) >= 5 {
			host = strings.Join(parts[:3], "/")
			owner = parts[3]
			repo = strings.TrimSuffix(parts[4], ".git")
			return host, owner, repo, nil
		}
	}

	// SSH or scp style
	clean := strings.TrimPrefix(raw, "git@")
	colonIdx := strings.Index(clean, ":")
	if colonIdx != -1 {
		host = "http://" + clean[:colonIdx]
		pathPart := clean[colonIdx+1:]
		pathParts := strings.Split(pathPart, "/")
		if len(pathParts) >= 2 {
			owner = pathParts[0]
			repo = strings.TrimSuffix(pathParts[1], ".git")
			return host, owner, repo, nil
		}
	}

	return "", "", "", fmt.Errorf("could not parse remote URL: %s", raw)
}

func getLatestTag(host, owner, repo, token string) (string, error) {
	url := fmt.Sprintf("%s/api/v1/repos/%s/%s/tags?limit=1", host, owner, repo)
	req, err := http.NewRequest("GET", url, nil)
	if err != nil {
		return "", err
	}
	if token != "" {
		req.Header.Set("Authorization", "token "+token)
	}
	resp, err := http.DefaultClient.Do(req)
	if err != nil {
		return "", err
	}
	defer resp.Body.Close()

	if resp.StatusCode != http.StatusOK {
		return "", fmt.Errorf("HTTP %d", resp.StatusCode)
	}

	var tags []TagInfo
	if err := json.NewDecoder(resp.Body).Decode(&tags); err != nil {
		return "", err
	}
	if len(tags) == 0 {
		return "", nil
	}
	return tags[0].Name, nil
}

func getLocalLatestTag(dir string) string {
	cmd := exec.Command("git", "-C", dir, "tag", "-l", "--sort=-v:refname")
	out, err := cmd.Output()
	if err != nil {
		return ""
	}
	lines := strings.Split(strings.TrimSpace(string(out)), "\n")
	if len(lines) > 0 && lines[0] != "" {
		return lines[0]
	}
	return ""
}

var semverRe = regexp.MustCompile(`^(v?)(\d+)\.(\d+)\.(\d+)(.*)$`)

func bumpVersion(current string, bumpType string) (string, error) {
	matches := semverRe.FindStringSubmatch(strings.TrimSpace(current))
	if len(matches) < 5 {
		return "", fmt.Errorf("tag '%s' is not standard semver (e.g. v1.2.3)", current)
	}

	prefix := matches[1]
	major, _ := strconv.Atoi(matches[2])
	minor, _ := strconv.Atoi(matches[3])
	patch, _ := strconv.Atoi(matches[4])

	switch strings.ToLower(bumpType) {
	case "major":
		major++
		minor = 0
		patch = 0
	case "minor", "middle":
		minor++
		patch = 0
	case "patch":
		patch++
	default:
		return "", fmt.Errorf("unknown bump type '%s', choose major/minor/patch", bumpType)
	}

	return fmt.Sprintf("%s%d.%d.%d", prefix, major, minor, patch), nil
}

func createRelease(host, owner, repo, token string, payload CreateReleaseReq) (*ReleaseResp, error) {
	url := fmt.Sprintf("%s/api/v1/repos/%s/%s/releases", host, owner, repo)
	bodyBytes, err := json.Marshal(payload)
	if err != nil {
		return nil, err
	}

	req, err := http.NewRequest("POST", url, bytes.NewReader(bodyBytes))
	if err != nil {
		return nil, err
	}
	req.Header.Set("Authorization", "token "+token)
	req.Header.Set("Content-Type", "application/json")

	resp, err := http.DefaultClient.Do(req)
	if err != nil {
		return nil, err
	}
	defer resp.Body.Close()

	respBody, _ := io.ReadAll(resp.Body)
	if resp.StatusCode != http.StatusOK && resp.StatusCode != http.StatusCreated {
		return nil, fmt.Errorf("status %d: %s", resp.StatusCode, string(respBody))
	}

	var result ReleaseResp
	if err := json.Unmarshal(respBody, &result); err != nil {
		return nil, err
	}
	return &result, nil
}
