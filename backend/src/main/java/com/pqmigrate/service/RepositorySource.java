package com.pqmigrate.service;

import java.net.URI;
import java.util.Set;
import org.springframework.http.HttpStatus;
import org.springframework.web.server.ResponseStatusException;

/** Public hosted repositories only; no arbitrary network destinations or embedded credentials. */
public final class RepositorySource {
    private RepositorySource() {}
    public static String normalize(String input) {
        try {
            if(input==null || input.length()>500) throw new IllegalArgumentException();
            String value=input.trim();
            if(value.matches("[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+")) value="https://github.com/"+value;
            URI uri=new URI(value);
            String host=uri.getHost()==null?"":uri.getHost().toLowerCase();
            if(!"https".equals(uri.getScheme()) || !Set.of("github.com","gitlab.com","bitbucket.org").contains(host)
                || uri.getUserInfo()!=null || (uri.getPort()!=-1 && uri.getPort()!=443) || uri.getQuery()!=null || uri.getFragment()!=null)
                throw new IllegalArgumentException();
            String path=uri.getRawPath();
            if(path.endsWith("/")) path=path.substring(0,path.length()-1);
            if(path.endsWith(".git")) path=path.substring(0,path.length()-4);
            String[] parts=path.substring(1).split("/",-1);
            if(parts.length<2 || (!host.equals("gitlab.com") && parts.length!=2)) throw new IllegalArgumentException();
            for(String part:parts) if(!part.matches("[A-Za-z0-9_.-]+") || part.equals(".") || part.equals("..") || part.startsWith("-")) throw new IllegalArgumentException();
            return "https://"+host+"/"+String.join("/",parts)+".git";
        } catch(Exception e) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST,"Use a public HTTPS repository URL from GitHub, GitLab or Bitbucket, or owner/repo");
        }
    }
    public static String ref(String value) {
        if(value==null || value.isBlank()) return "";
        value=value.trim();
        if(!value.matches("[A-Za-z0-9][A-Za-z0-9._/-]{0,149}") || value.contains("..") || value.endsWith(".lock") || value.endsWith("/"))
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST,"Invalid branch or tag");
        return value;
    }
}
